"""Two-step administrator approval. Only reviewed, unchanged rows may be accepted."""
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.db import transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import render,redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from .views import admin, allowed, audit, snapshot, Version, localdate, register_index

SALT = "record-book.accept.v1"

@login_required
@require_POST
@transaction.atomic
def accept(request):
    admin(request)
    confirmed = "ticket" in request.POST
    try:
        if confirmed:
            uid, items = signing.loads(request.POST["ticket"], salt=SALT, max_age=600)
            if uid != request.user.pk:
                raise ValueError()
        else:
            items = [list(map(int, s.split(":"))) for s in request.POST.getlist("selection")]
        if not 1 <= len(items) <= 25 or len({i for i, rev, person in items}) != len(items):
            raise ValueError()
        if any(not 0 < i < 2**63 for i, rev, person in items):
            raise ValueError()
    except (ValueError, TypeError, signing.BadSignature):
        return HttpResponseBadRequest("Select 1–25 applications again. Review links expire after 10 minutes.")
    entries = allowed(request).select_for_update().select_related("student","offering").in_bulk([x[0] for x in items])
    idx = register_index(request)
    valid, skipped = [], []
    for key, rev, person in items:
        e = entries.get(key)
        if not e or e.status != "Applied" or e.revision != rev or e.student.revision != person:
            skipped.append(f"REG-{key} changed or is no longer pending.")
        elif key in idx.dupes or e.student_id in idx.possible:
            skipped.append(f"REG-{key} needs duplicate review.")
        else:
            valid.append(e)
    if not confirmed:
        ticket = signing.dumps([request.user.pk, [[e.pk,e.revision,e.student.revision] for e in valid]],salt=SALT)
        return render(request,"accept.html",dict(valid=valid,skipped=skipped,ticket=ticket))
    for e in valid:
        Version.objects.create(entry=e, actor=request.user, reason="Active", snapshot=snapshot(e))
        e.status = "Active"
        e.enrolled = localdate()
        e.revision += 1
        e.save(update_fields=["status","enrolled","revision"])
        audit(request, "Active", e, "Applied → Active (bulk acceptance)")
    messages.success(request,f"Accepted {len(valid)} applications. Skipped {len(skipped)}. Payment status unchanged.")
    for reason in skipped:
        messages.warning(request,reason)
    return redirect("/register/?status=Applied")
