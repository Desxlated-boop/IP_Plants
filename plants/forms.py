"""Формы коллекции."""
from django import forms
from plants.models import Plant


class PlantForm(forms.ModelForm):
    class Meta:
        model = Plant
        fields = (
            "name", "species", "interval_days", "last_watered", "location"
        )
        widgets = {"last_watered": forms.DateInput(attrs={"type": "date"})}

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Введите название растения.")
        return name
