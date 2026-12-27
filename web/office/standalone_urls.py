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
