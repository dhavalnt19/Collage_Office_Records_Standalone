from django.urls import path
from .urls import urlpatterns as common
from records.local_setup import setup

urlpatterns = [p for p in common if str(p.pattern) not in ("sharing/", "pair/")]
urlpatterns.insert(0, path("first-setup/", setup))
