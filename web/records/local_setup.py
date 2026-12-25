"""One-time administrator setup, tied to the secret supplied by the local launcher."""
import os
import secrets
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods
from .models import Event

class SetupForm(forms.Form):
    username = forms.CharField(max_length=150)
    password = forms.CharField(strip=False, widget=forms.PasswordInput)
    repeat_password = forms.CharField(strip=False, widget=forms.PasswordInput)

    def clean(self):
        info = super().clean()
        if info.get("password") and info.get("password") != info.get("repeat_password"):
            self.add_error("repeat_password", "Passwords do not match.")
        if info.get("username") and info.get("password"):
            user = User(username=info["username"])
            try:
                user.full_clean(exclude=["password"])
                validate_password(info["password"], user)
            except ValidationError as exc:
                self.add_error("password", exc)
        return info

@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
@transaction.atomic
def setup(request):
    token = os.environ.get("COLLAGE_SETUP_TOKEN", "")
    if User.objects.exists() or not token:
        raise Http404
    supplied = request.GET.get("token", "")
    if supplied and secrets.compare_digest(supplied, token):
        request.session["setup_authorized"] = token
        return redirect("/first-setup/")
    if not secrets.compare_digest(request.session.get("setup_authorized", ""), token):
        raise Http404
    form = SetupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        User.objects.create_superuser(form.cleaned_data["username"], password=form.cleaned_data["password"])
        Event.objects.create(action="First local administrator created")
        request.session.flush()
        return redirect("/login/")
    return render(request, "first_setup.html", {"form": form})
