"""Проверки ORM, фильтрации и административной панели."""
from datetime import date

from django.contrib.auth import get_user_model
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse

from locations.models import Location
from owners.models import Owner
from plants.models import Plant
from waterings.models import WateringLog


class CollectionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = Owner.objects.create(name="Анна")
        cls.location = Location.objects.create(name="Окно", light="яркий")
        cls.plant = Plant.objects.create(
            name="Фикус", species="Ficus", interval_days=7,
            last_watered=date(2026, 10, 1), owner=cls.owner,
            location=cls.location,
        )
        for day in range(1, 13):
            WateringLog.objects.create(
                plant=cls.plant, watered_on=date(2026, 10, day)
            )
        cls.admin_user = get_user_model().objects.create_superuser(
            username="admin_test", password="test-password"
        )

    def test_related_objects_are_protected(self):
        with self.assertRaises(ProtectedError):
            self.plant.delete()

    def test_generated_field_updates(self):
        self.plant.refresh_from_db()
        self.assertFalse(self.plant.is_infrequent)
        self.plant.interval_days = 21
        self.plant.save(update_fields=["interval_days"])
        self.plant.refresh_from_db()
        self.assertTrue(self.plant.is_infrequent)

    def test_slug_detail(self):
        self.assertEqual(self.plant.slug, f"plant-{self.plant.pk}")
        response = self.client.get(self.plant.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Фикус")
        missing = self.client.get("/plants/p/missing/")
        self.assertEqual(missing.status_code, 404)

    def test_journal_filter_and_pagination(self):
        response = self.client.get(reverse("waterings:list"), {
            "q": "Фикус", "date_from": "2026-10-05", "sort": "oldest"
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page"].paginator.count, 8)
        self.assertEqual(response.context["logs"][0].watered_on.day, 5)
        response = self.client.get(reverse("waterings:list"), {"page": 2})
        self.assertEqual(len(response.context["logs"]), 2)
        response = self.client.get(reverse("waterings:list"), {
            "owner": self.owner.pk, "plant": self.plant.pk,
            "date_to": "2026-10-03",
        })
        self.assertEqual(response.context["page"].paginator.count, 3)

    def test_admin_model_registration(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("admin:plants_plant_changelist"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Фикус")

    def test_statistics_use_orm(self):
        response = self.client.get(reverse("plants:statistics"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Фикус: 12")

    def test_admin_action_records_watering(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse("admin:plants_plant_changelist"), {
            "action": "water_today", "_selected_action": [self.plant.pk],
        })
        self.assertEqual(response.status_code, 302)
        self.plant.refresh_from_db()
        self.assertEqual(self.plant.waterings.count(), 13)

    def test_admin_action_uses_database_expression(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse("admin:plants_plant_changelist"), {
            "action": "extend_interval", "_selected_action": [self.plant.pk],
        })
        self.assertEqual(response.status_code, 302)
        self.plant.refresh_from_db()
        self.assertEqual(self.plant.interval_days, 8)

    def test_admin_requires_permission(self):
        user = get_user_model().objects.create_user(
            username="staff_test", password="test-password", is_staff=True
        )
        self.client.force_login(user)
        response = self.client.get(reverse("admin:plants_plant_changelist"))
        self.assertEqual(response.status_code, 403)

    def test_create_and_private_edit(self):
        first = get_user_model().objects.create_user(
            username="first", password="test-password"
        )
        second = get_user_model().objects.create_user(
            username="second", password="test-password"
        )
        url = reverse("plants:add")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(first)
        response = self.client.post(url, {
            "name": "Тестовое растение", "species": "Ficus",
            "interval_days": 7, "last_watered": "2026-10-01",
            "created_by": second.pk,
        })
        self.assertEqual(response.status_code, 302)
        plant = Plant.objects.get(name="Тестовое растение")
        self.assertEqual(plant.created_by, first)
        edit = reverse("plants:edit", args=[plant.pk])
        self.assertEqual(self.client.get(edit).status_code, 200)
        self.client.force_login(second)
        self.assertEqual(self.client.get(edit).status_code, 404)
        detail = self.client.get(plant.get_absolute_url())
        self.assertEqual(detail.status_code, 404)
        listing = self.client.get(reverse("plants:list"))
        self.assertNotContains(listing, plant.name)


class AccountAndFormTests(TestCase):
    def test_registration_profile_and_password_reset(self):
        from django.core import mail
        from django.test import override_settings

        response = self.client.post(reverse("register"), {
            "username": "gardener", "email": "gardener@example.com",
            "password1": "Garden-password-459",
            "password2": "Garden-password-459",
        })
        self.assertRedirects(response, reverse("register_done"))
        user = get_user_model().objects.get(username="gardener")
        self.client.force_login(user)
        self.client.post(reverse("profile"), {
            "first_name": "Анна", "last_name": "",
            "email": "new@example.com", "username": "someone_else",
        })
        user.refresh_from_db()
        self.assertEqual(user.username, "gardener")
        self.assertEqual(user.first_name, "Анна")
        self.client.logout()
        backend = "django.core.mail.backends.locmem.EmailBackend"
        with override_settings(EMAIL_BACKEND=backend):
            response = self.client.post(reverse("password_reset"), {
                "email": "new@example.com",
            })
            self.assertEqual(response.status_code, 302)
            self.assertEqual(len(mail.outbox), 1)

    def test_watering_form_limits_plant_and_updates_date(self):
        from django.utils import timezone

        first = get_user_model().objects.create_user(username="first")
        second = get_user_model().objects.create_user(username="second")
        plant = Plant.objects.create(
            name="Фикус", interval_days=7, last_watered=date(2020, 1, 1),
            created_by=first,
        )
        self.client.force_login(second)
        response = self.client.post(reverse("waterings:add"), {
            "plant": plant.pk, "watered_on": timezone.localdate().isoformat(),
            "note": "Полив",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(WateringLog.objects.exists())
        self.client.force_login(first)
        response = self.client.post(reverse("waterings:add"), {
            "plant": plant.pk, "watered_on": timezone.localdate().isoformat(),
            "note": "Полив",
        })
        self.assertEqual(response.status_code, 302)
        plant.refresh_from_db()
        self.assertEqual(plant.last_watered, timezone.localdate())
        log = WateringLog.objects.get()
        self.client.force_login(second)
        edit = reverse("waterings:edit", args=[log.pk])
        self.assertEqual(self.client.get(edit).status_code, 404)

    def test_invalid_date_range_is_reported(self):
        response = self.client.get(reverse("waterings:list"), {
            "date_from": "2026-10-10", "date_to": "2026-10-01",
        })
        self.assertContains(response, "Начальная дата позже конечной")


class WateringWorkflowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="owner")
        self.other = get_user_model().objects.create_user(username="other")
        self.plant = Plant.objects.create(
            name="Монстера", created_by=self.user, interval_days=7,
            last_watered=date(2020, 1, 1),
        )
        self.client.force_login(self.user)

    def test_edit_and_cancel_recalculate_date(self):
        create = reverse("waterings:add")
        self.client.post(create, {
            "plant": self.plant.pk, "watered_on": "2020-03-01", "note": "",
        })
        log = WateringLog.objects.get()
        edit = reverse("waterings:edit", args=[log.pk])
        response = self.client.post(edit, {
            "plant": self.plant.pk, "watered_on": "2020-02-01", "note": "да",
        })
        self.assertEqual(response.status_code, 302)
        self.plant.refresh_from_db()
        self.assertEqual(self.plant.last_watered, date(2020, 2, 1))
        cancel = reverse("waterings:cancel", args=[log.pk])
        self.assertEqual(self.client.get(cancel).status_code, 405)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(cancel).status_code, 404)
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(cancel).status_code, 302)
        log.refresh_from_db()
        self.plant.refresh_from_db()
        self.assertTrue(log.is_cancelled)
        self.assertEqual(self.plant.last_watered, date(2020, 1, 1))
        self.assertEqual(self.client.get(edit).status_code, 404)

    def test_manager_group_permission(self):
        from django.contrib.auth.models import Group

        group = Group.objects.get(name="Менеджеры поливов")
        self.other.groups.add(group)
        self.client.post(reverse("waterings:add"), {
            "plant": self.plant.pk, "watered_on": "2020-03-01", "note": "",
        })
        log = WateringLog.objects.get()
        self.client.force_login(self.other)
        response = self.client.get(reverse("waterings:detail", args=[log.pk]))
        self.assertContains(response, "Менеджер поливов")
        self.assertEqual(self.client.post(
            reverse("waterings:cancel", args=[log.pk])
        ).status_code, 302)
        log.refresh_from_db()
        self.assertTrue(log.is_cancelled)

    def test_duplicate_watering_is_rejected(self):
        url = reverse("waterings:add")
        data = {"plant": self.plant.pk, "watered_on": "2020-03-01"}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        response = self.client.post(url, data)
        self.assertContains(response, "уже записан")
        self.assertEqual(WateringLog.objects.count(), 1)

    def test_move_watering_between_owned_plants(self):
        other_plant = Plant.objects.create(
            name="Кактус", created_by=self.user, interval_days=7,
            last_watered=date(2020, 1, 2),
        )
        self.client.post(reverse("waterings:add"), {
            "plant": self.plant.pk, "watered_on": "2020-03-01", "note": "",
        })
        log = WateringLog.objects.get()
        self.client.post(reverse("waterings:edit", args=[log.pk]), {
            "plant": other_plant.pk, "watered_on": "2020-02-01", "note": "",
        })
        self.plant.refresh_from_db()
        other_plant.refresh_from_db()
        self.assertEqual(self.plant.last_watered, date(2020, 1, 1))
        self.assertEqual(other_plant.last_watered, date(2020, 2, 1))
