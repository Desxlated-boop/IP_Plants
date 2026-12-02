"""Представления главной страницы и страницы 404."""
from datetime import date

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.generic import TemplateView

from plantly.mixins import DataMixin

from homepage.data import load_data
from models.plants import get_plants_needing_water


class HomeView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    title_page = "Главная — IP Plants"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        owners, locations, plants, _ = load_data(self.request)
        thirsty = get_plants_needing_water(plants, date.today())
        context.update(
            plants_count=len(plants), owners_count=len(owners),
            locations_count=len(locations), thirsty_count=len(thirsty),
        )
        return context


def page_not_found(
    request: HttpRequest,
    exception: Exception,
) -> HttpResponse:
    """Собственная страница 404 (работает при DEBUG = False)."""
    return render(request, "404.html", status=404)
