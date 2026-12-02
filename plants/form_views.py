"""Классовые представления добавления и редактирования растений."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, UpdateView

from plants.forms import PlantForm
from plants.models import Plant


class PlantCreateView(LoginRequiredMixin, CreateView):
    model = Plant
    form_class = PlantForm
    template_name = "plants/plant_form.html"

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class PlantUpdateView(LoginRequiredMixin, UpdateView):
    model = Plant
    form_class = PlantForm
    template_name = "plants/plant_form.html"

    def get_queryset(self):
        return Plant.objects.filter(created_by=self.request.user)

    def form_valid(self, form):
        if "last_watered" in form.changed_data:
            form.instance.watering_baseline = form.cleaned_data["last_watered"]
        return super().form_valid(form)
