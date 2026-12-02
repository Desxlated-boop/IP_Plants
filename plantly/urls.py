"""Корневая маршрутизация проекта Plantly."""
from django.contrib import admin
from django.conf import settings
from django.urls import include, path
from django.views.generic import TemplateView
from homepage.account_views import ProfileView, RegistrationView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/register/", RegistrationView.as_view(), name="register"),
    path("accounts/register/done/", TemplateView.as_view(
        template_name="registration/register_done.html"),
         name="register_done"),
    path("accounts/profile/", ProfileView.as_view(), name="profile"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("homepage.urls")),
    path("plants/", include("plants.urls")),
    path("owners/", include("owners.urls")),
    path("locations/", include("locations.urls")),
    path("waterings/", include("waterings.urls")),
]

if settings.DEBUG:
    urlpatterns.append(path("__debug__/", include("debug_toolbar.urls")))

handler404 = "homepage.views.page_not_found"
