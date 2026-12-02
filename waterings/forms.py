"""Проверка параметров фильтра журнала поливов."""
from django import forms
from django.utils import timezone

from plants.models import Plant
from waterings.models import WateringLog


class WateringFilterForm(forms.Form):
    q = forms.CharField(required=False)
    owner = forms.IntegerField(required=False, min_value=1)
    plant = forms.IntegerField(required=False, min_value=1)
    date_from = forms.DateField(required=False)
    date_to = forms.DateField(required=False)
    sort = forms.ChoiceField(required=False, choices=(
        ("newest", "Сначала новые"), ("oldest", "Сначала старые"),
    ))

    def clean(self):
        data = super().clean()
        start, end = data.get("date_from"), data.get("date_to")
        if start and end and start > end:
            raise forms.ValidationError("Начальная дата позже конечной.")
        return data


class WateringForm(forms.ModelForm):
    class Meta:
        model = WateringLog
        fields = ("plant", "watered_on", "note")
        widgets = {"watered_on": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["plant"].queryset = Plant.objects.filter(created_by=user)

    def clean_watered_on(self):
        value = self.cleaned_data["watered_on"]
        if value > timezone.localdate():
            raise forms.ValidationError("Дата полива не может быть в будущем.")
        return value

    def clean(self):
        data = super().clean()
        plant, day = data.get("plant"), data.get("watered_on")
        if plant and day:
            same_day = WateringLog.objects.filter(
                plant=plant, watered_on=day, is_cancelled=False
            ).exclude(pk=self.instance.pk)
            if same_day.exists():
                raise forms.ValidationError(
                    "Полив этого растения на эту дату уже записан."
                )
        return data
