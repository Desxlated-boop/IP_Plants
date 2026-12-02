"""Учебная группа для управления поливами."""
from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def create_watering_managers(sender, using, **kwargs):
    if sender.label != "waterings":
        return
    permission = Permission.objects.using(using).filter(
        content_type__app_label="waterings", codename="cancel_any_watering"
    ).first()
    if permission:
        group, _ = Group.objects.using(using).get_or_create(
            name="Менеджеры поливов"
        )
        group.permissions.add(permission)
