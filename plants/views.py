"""Представления приложения plants."""
from datetime import date

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.shortcuts import get_object_or_404
from django.views.generic import DetailView, ListView

from homepage.data import load_data
from models.plants import get_plants_needing_water
from plants.models import Plant


class PlantListView(ListView):
    model = Plant
    template_name = "plants/plant_list.html"
    context_object_name = "plants"
    paginate_by = 10

    def get_queryset(self):
        return Plant.objects.visible_to(self.request.user).select_related(
            "owner", "location"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["thirsty_ids"] = {
            plant.pk for plant in context["plants"] if plant.needs_watering()
        }
        return context


class PlantDetailView(DetailView):
    model = Plant
    template_name = "plants/plant_detail.html"
    context_object_name = "plant"

    def get_queryset(self):
        return Plant.objects.visible_to(self.request.user).select_related(
            "owner", "location"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["thirsty_ids"] = (
            {self.object.pk} if self.object.needs_watering() else set()
        )
        context["waterings"] = self.object.waterings.all()
        return context


def plant_list(request: HttpRequest) -> HttpResponse:
    """Страница /plants/: список растений."""
    _, _, plants, _ = load_data(request)
    thirsty = get_plants_needing_water(plants, date.today())
    context = {
        "plants": plants,
        "thirsty_ids": {plant.id for plant in thirsty},
    }
    return render(request, "plants/plant_list.html", context)


def plants_thirsty(request: HttpRequest) -> HttpResponse:
    """Страница /plants/thirsty/: кого пора поливать сегодня."""
    today = date.today()
    _, _, plants, _ = load_data(request)
    thirsty = get_plants_needing_water(plants, today)
    context = {
        "plants": thirsty,
        "thirsty_ids": {plant.id for plant in thirsty},
        "today": today,
    }
    return render(request, "plants/plants_thirsty.html", context)


def plant_detail(request: HttpRequest, plant_id: int) -> HttpResponse:
    """Страница /plants/<id>/: растение, связи и история поливов."""
    _, _, plants, logs = load_data(request)
    plant = plants.filter(pk=plant_id).first()
    thirsty_ids = set()
    history = []
    if plant is not None:
        history = logs.filter(plant_id=plant.id)
        if plant.needs_watering(date.today()):
            thirsty_ids.add(plant.id)
    context = {
        "plant": plant,
        "thirsty_ids": thirsty_ids,
        "waterings": history,
    }
    return render(
        request,
        "plants/plant_detail.html",
        context,
        status=404 if plant is None else 200,
    )


def plant_detail_slug(request: HttpRequest, slug: str) -> HttpResponse:
    """Открыть растение по постоянному текстовому адресу."""
    plant = get_object_or_404(Plant, slug=slug)
    return plant_detail(request, plant.pk)
