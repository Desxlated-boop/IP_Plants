from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from plants.models import Plant
from .models import User


class PlantInline(admin.TabularInline):
    model = Plant
    extra = 0
    fields = ("name", "species", "interval_days")
    show_change_link = True


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Дополнительные данные", {
        "fields": ("phone",),
    }),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Дополнительные данные", {
        "fields": ("email", "phone"),
    }),)
    inlines = (PlantInline,)
