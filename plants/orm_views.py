"""Статистика по актуальным данным Django ORM."""
from django.db.models import Count, Q
from django.shortcuts import render

from locations.models import Location
from owners.models import Owner
from plants.models import Plant
from waterings.models import WateringLog


def statistics(request):
    """Количество растений и поливов с группировкой по связям."""
    visible = Q(plants__created_by__isnull=True)
    if request.user.has_perm("waterings.cancel_any_watering"):
        visible = Q()
    elif request.user.is_authenticated:
        visible |= Q(plants__created_by=request.user)
    plants = Plant.objects.visible_to(request.user)
    context = {
        "plant_total": plants.count(),
        "watering_total": WateringLog.objects.filter(plant__in=plants).count(),
        "frequent_total": plants.frequent_watering().count(),
        "owners": Owner.objects.annotate(
            plant_count=Count("plants", filter=visible)
        ),
        "locations": Location.objects.annotate(
            plant_count=Count("plants", filter=visible)
        ),
        "plants": plants.with_watering_count(),
    }
    return render(request, "plants/orm_statistics.html", context)
