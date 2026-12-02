"""Регистрация и редактирование собственного профиля."""
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import get_user_model
from django import forms
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(label="Электронная почта", required=True)

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email")


class RegistrationView(CreateView):
    form_class = RegistrationForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("register_done")


class ProfileForm(UserChangeForm):
    password = None

    class Meta:
        model = get_user_model()
        fields = ("first_name", "last_name", "email", "phone")


class ProfileView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "registration/profile.html"
    success_url = reverse_lazy("profile")

    def get_object(self, queryset=None):
        return self.request.user
