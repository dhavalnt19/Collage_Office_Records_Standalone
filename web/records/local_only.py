from django.http import HttpResponseBadRequest

class LocalOnly:
    def __init__(self, get_response):
        self.next = get_response

    def __call__(self, request):
        if request.META.get("REMOTE_ADDR") not in {"127.0.0.1", "::1"}:
            return HttpResponseBadRequest("Local computer only.")
        request.get_host()  # Enforce allowed hosts even on unauthenticated pages.
        if request.headers.get("X-Office-Gateway"):
            return HttpResponseBadRequest("Network sharing is disabled.")
        response = self.next(request)
        response["Cache-Control"] = "private, no-store"
        return response
