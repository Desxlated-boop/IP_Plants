"""Представления приложения waterings."""
from datetime import date

from django.db.models import QuerySet
from django.http import Http404
from django.shortcuts import render

from homepage.data import load_data
from models.plants import get_plants_needing_water
from models.waterings import find_watering_by_id, sort_waterings
from waterings.forms import WateringFilterForm, WateringForm
from waterings.models import WateringLog
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView
from plantly.mixins import DataMixin
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST


class WateringListView(DataMixin, ListView):
    template_name = "waterings/watering_list.html"
    context_object_name = "logs"
    title_page = "Журнал поливов — IP Plants"

    def get_queryset(self):
        self.owners, _, self.plants, logs = load_data(self.request)
        self.filter_form = WateringFilterForm(self.request.GET)
        self.valid = self.filter_form.is_valid()
        self.filter_data = self.filter_form.cleaned_data if self.valid else {}
        data = self.filter_data
        if isinstance(logs, QuerySet):
            if data.get("q"):
                logs = logs.filter(plant__name__icontains=data["q"])
            if data.get("owner"):
                logs = logs.filter(plant__owner_id=data["owner"])
            if data.get("plant"):
                logs = logs.filter(plant_id=data["plant"])
            if data.get("date_from"):
                logs = logs.filter(watered_on__gte=data["date_from"])
            if data.get("date_to"):
                logs = logs.filter(watered_on__lte=data["date_to"])
            order = ("watered_on", "pk") if data.get("sort") == "oldest" else (
                "-watered_on", "-pk"
            )
            return logs.order_by(*order)
        return sort_waterings(logs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        data = self.filter_data
        params = self.request.GET.copy()
        params.pop("page", None)
        context.update(
            page=context["page_obj"], page_params=params.urlencode(),
            filter_form=self.filter_form, owners=self.owners,
            plants=self.plants,
            query=data.get("q") or "",
            date_from=(data["date_from"].isoformat()
                       if data.get("date_from") else ""),
            date_to=data["date_to"].isoformat() if data.get("date_to") else "",
            owner_id=str(data.get("owner") or ""),
            plant_id=str(data.get("plant") or ""),
            sorting=data.get("sort") or "newest",
            error="" if self.valid else "Проверьте параметры фильтра.",
            thirsty_ids={p.id for p in get_plants_needing_water(
                self.plants, date.today()
            )},
        )
        return context


class WateringDetailView(DataMixin, DetailView):
    template_name = "waterings/watering_detail.html"
    context_object_name = "log"
    title_page = "Полив — IP Plants"
    pk_url_kwarg = "log_id"

    def get_object(self, queryset=None):
        _, _, self.plants, logs = load_data(self.request)
        log = find_watering_by_id(logs, self.kwargs["log_id"])
        if log is None:
            raise Http404
        return log

    def get(self, request, *args, **kwargs):
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            return render(
                request, self.template_name, {"log": None}, status=404
            )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["thirsty_ids"] = {p.id for p in get_plants_needing_water(
            self.plants, date.today()
        )}
        return context


def update_last_watered(plant):
    """Дата полива — максимум исходной даты и активных записей журнала."""
    dates = list(plant.waterings.filter(is_cancelled=False).values_list(
        "watered_on", flat=True
    ))
    if plant.watering_baseline:
        dates.append(plant.watering_baseline)
    if dates:
        plant.last_watered = max(dates)
        plant.save(update_fields=["last_watered"])


class OwnWateringMixin(DataMixin, LoginRequiredMixin):
    """Изменять можно только активные поливы своих растений."""
    model = WateringLog
    title_page = "Полив — IP Plants"
    form_class = WateringForm
    template_name = "waterings/watering_form.html"
    success_url = reverse_lazy("waterings:list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_queryset(self):
        return WateringLog.objects.filter(
            plant__created_by=self.request.user, is_cancelled=False
        )

    def form_valid(self, form):
        with transaction.atomic():
            previous_plant = None
            if self.object:
                previous_plant = WateringLog.objects.select_related(
                    "plant"
                ).get(pk=self.object.pk).plant
            plant = form.cleaned_data["plant"]
            for item in (previous_plant, plant):
                if item and item.watering_baseline is None:
                    item.watering_baseline = item.last_watered
                    item.save(update_fields=["watering_baseline"])
            response = super().form_valid(form)
            if previous_plant and previous_plant.pk != plant.pk:
                update_last_watered(previous_plant)
            update_last_watered(plant)
        return response


class WateringCreateView(OwnWateringMixin, CreateView):
    pass


class WateringUpdateView(OwnWateringMixin, UpdateView):
    pass


@login_required
@require_POST
def cancel_watering(request, pk):
    logs = WateringLog.objects.filter(is_cancelled=False)
    if not request.user.has_perm("waterings.cancel_any_watering"):
        logs = logs.filter(plant__created_by=request.user)
    with transaction.atomic():
        log = get_object_or_404(logs.select_related("plant"), pk=pk)
        plant = log.plant
        if plant.watering_baseline is None:
            plant.watering_baseline = plant.last_watered
            plant.save(update_fields=["watering_baseline"])
        log.is_cancelled = True
        log.save(update_fields=["is_cancelled"])
        update_last_watered(plant)
    return redirect("waterings:detail", log_id=pk)
