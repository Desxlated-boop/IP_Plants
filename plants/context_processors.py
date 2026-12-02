"""Общие сведения о коллекции для шаблонов."""
from plants.models import Plant


def collection_summary(request):
    count = Plant.objects.visible_to(request.user).count()
    return {"collection_plant_count": count}
