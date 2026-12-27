"""Standalone display settings and administrator-managed portraits."""
import base64
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseBadRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST
from PIL import Image, ImageOps

from .models import User, Workspace
from .views import admin, audit

COLUMNS = ["Reference", "Student", "Course / batch", "Applied", "Fee", "Status"]


def compress(file):
    if file.size > 2 * 1024 * 1024:
        raise ValueError
    with Image.open(file, formats=("JPEG", "PNG")) as photo:
        if photo.width * photo.height > 6000000 or getattr(photo, "is_animated", False):
            raise ValueError
        pixels = ImageOps.exif_transpose(photo).convert("RGBA")
        pixels = ImageOps.fit(pixels, (256, 256), Image.Resampling.LANCZOS)
        plain = Image.new("RGB", pixels.size, "white")
        plain.paste(pixels, mask=pixels.getchannel("A"))
        result = BytesIO()
        plain.save(result, "JPEG", quality=85, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(result.getvalue()).decode("ascii")


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def portrait(request, pk):
    admin(request)
    teacher = get_object_or_404(User, pk=pk, is_staff=False, is_superuser=False, is_active=True)
    if request.method == "POST":
        removing = request.POST.get("action") == "remove"
        try:
            value = "" if removing else compress(request.FILES["photo"])
        except (KeyError, ValueError, SyntaxError, OSError, Image.DecompressionBombError):
            messages.error(request, "Choose a valid JPEG or PNG up to 2 MB and 6 megapixels.")
        else:
            Workspace.objects.update_or_create(user=teacher, defaults={"portrait": value})
            audit(request, "Faculty photo removed" if removing else "Faculty photo updated",
                  d=teacher.username)
            messages.success(request, "Faculty photo removed." if removing else "Faculty photo saved.")
            return redirect("/faculty/")
    return render(request, "portrait.html", {"teacher": teacher})


@login_required
@require_POST
@transaction.atomic
def preferences(request):
    if request.POST.get("action") == "sidebar":
        workspace, _ = Workspace.objects.get_or_create(user=request.user)
        workspace.preferences["collapsed"] = request.POST.get("collapsed") == "on"
        workspace.save(update_fields=["preferences"])
        return HttpResponse(status=204)
    prefs = {k: request.POST.get(k) == "on" for k in ("collapsed", "compact", "show_title")}
    prefs["hidden"] = [i for i in range(2, 5) if "hide%d" % i in request.POST]
    try:
        widths = [int(request.POST.get("w%d" % i) or 0) for i in range(6)]
    except ValueError:
        return HttpResponseBadRequest("Invalid width")
    if any(w and not 100 <= w <= 600 for w in widths):
        return HttpResponseBadRequest("Choose a width between 100 and 600.")
    prefs["widths"] = widths
    Workspace.objects.update_or_create(user=request.user, defaults={"preferences": prefs})
    return redirect(request.POST.get("back") if request.POST.get("back") in ("/register/", "/") else "/")


@login_required
def reports(request):
    admin(request)
    return render(request, "reports.html")
