"""Маршруты приложения waterings."""
from django.urls import path

from . import views

app_name = "waterings"

urlpatterns = [
    path("", views.WateringListView.as_view(), name="list"),
    path("add/", views.WateringCreateView.as_view(), name="add"),
    path("<int:pk>/edit/", views.WateringUpdateView.as_view(), name="edit"),
    path("<int:pk>/cancel/", views.cancel_watering, name="cancel"),
    path("<int:log_id>/", views.WateringDetailView.as_view(), name="detail"),
]
