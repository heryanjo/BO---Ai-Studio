from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core import signing
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache


class FirstAdminForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ("username", "email")


def invitation():
    return signing.dumps("create-first-admin", salt="studio.local.enrollment")


@never_cache
def first_admin(request):
    if settings.PRODUCTION or request.META.get("REMOTE_ADDR") not in (
        "127.0.0.1",
        "::1",
    ):
        raise Http404
    if User.objects.exists():
        return redirect("login")
    token = request.GET.get("token")
    if token:
        try:
            allowed = signing.loads(
                token, salt="studio.local.enrollment", max_age=86400
            )
        except signing.BadSignature:
            raise Http404 from None
        if allowed != "create-first-admin":
            raise Http404
        request.session["enrollment"] = token
        return redirect("first-admin")
    try:
        signing.loads(
            request.session.get("enrollment", ""),
            salt="studio.local.enrollment",
            max_age=86400,
        )
    except signing.BadSignature:
        raise Http404 from None
    form = FirstAdminForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            if User.objects.exists():
                return redirect("login")
            user = form.save(commit=False)
            user.is_superuser = user.is_staff = True
            user.save()
        request.session.pop("enrollment", None)
        login(request, user)
        return redirect("studio")
    return render(request, "studio/bootstrap.html", {"form": form})
