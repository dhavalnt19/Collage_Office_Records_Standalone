from django.urls import path
from .urls import urlpatterns as common
from records.local_setup import setup

urlpatterns = [p for p in common if str(p.pattern) not in ("sharing/", "pair/")]
urlpatterns.insert(0, path("first-setup/", setup))

from records import hybrid, views

urlpatterns += [
    path("register/", views.home),
    path("reports/", hybrid.reports),
    path("faculty/<int:pk>/photo/", hybrid.portrait),
    path("preferences/", hybrid.preferences),
]

from records.acceptance import accept
from records.updates import manager
urlpatterns += [path("accept/", accept), path("system/updates/", manager)]

from django.http import HttpResponse

def session_state(request):
    return HttpResponse(status=204 if request.user.is_authenticated else 401)

urlpatterns.append(path("session-state/", session_state))
