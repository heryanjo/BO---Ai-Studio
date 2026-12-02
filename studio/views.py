from datetime import timedelta
from functools import wraps
from uuid import UUID, uuid4

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import AccountForm, PromptForm
from .media import thumbnail
from .models import Generation, Preferences, Prompt
from .providers import kling, simulation


def brand(request):
    return {"studio_name": Preferences.current().name}


def admin_only(fn):
    @login_required
    @wraps(fn)
    def inner(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied
        return fn(request, *args, **kwargs)

    return inner


@never_cache
def sign_in(request):
    if request.user.is_authenticated:
        return redirect("studio")
    error = ""
    if request.method == "POST":
        identity = request.POST.get("identity", "").strip()
        throttle = "login:" + request.META.get("REMOTE_ADDR", "")
        if cache.get(throttle, 0) >= 12:
            error = "Too many attempts. Try again in 5 minutes."
        else:
            user = User.objects.filter(username__iexact=identity).first()
            if not user and "@" in identity:
                user = User.objects.filter(email__iexact=identity).first()
            account = authenticate(
                request,
                username=user.username if user else identity,
                password=request.POST.get("password", ""),
            )
            if account:
                login(request, account)
                cache.delete(throttle)
                return redirect("studio")
            cache.add(throttle, 0, 300)
            cache.incr(throttle)
            error = "Incorrect username or password, or the account is disabled."
    return render(request, "studio/login.html", {"error": error})


@require_POST
def sign_out(request):
    logout(request)
    return redirect("login")


@login_required
@never_cache
def workspace(request):
    simulation.synchronize()
    jobs = Generation.objects.filter(owner=request.user)
    selected = (
        get_object_or_404(jobs, pk=request.GET["view"])
        if valid_uuid(request.GET.get("view"))
        else jobs.first()
    )
    reuse = (
        get_object_or_404(jobs, pk=request.GET["reuse"])
        if valid_uuid(request.GET.get("reuse"))
        else None
    )
    prompt = (
        get_object_or_404(Prompt, pk=request.GET["apply"], owner=request.user)
        if request.GET.get("apply", "").isdigit()
        else None
    )
    return render(
        request,
        "studio/workspace.html",
        {
            "page": "studio",
            "recent": jobs[:4],
            "selected": selected,
            "reuse": reuse,
            "initial_prompt": prompt.body
            if prompt
            else (reuse.prompt if reuse else ""),
            "prompts": Prompt.objects.filter(owner=request.user),
            "request_id": uuid4(),
            "config": Preferences.current(),
        },
    )


def valid_uuid(value):
    try:
        return UUID(value or "")
    except ValueError:
        return None


@login_required
@require_POST
def generate(request):
    key = valid_uuid(request.POST.get("request_id"))
    if not key:
        return JsonResponse({"error": "Reload the form and try again."}, status=400)
    existing = Generation.objects.filter(owner=request.user, request_id=key).first()
    if existing:
        return JsonResponse({"id": str(existing.pk)})
    cfg = Preferences.current()
    if not cfg.generation_enabled:
        return JsonResponse(
            {"error": "Video generation has been paused by an administrator."},
            status=403,
        )
    prompt = request.POST.get("prompt", "").strip()
    ratio = request.POST.get("ratio")
    resolution = request.POST.get("resolution", "720p")
    try:
        duration = int(request.POST.get("duration", "0"))
        if (
            not prompt
            or duration not in simulation.DURATIONS
            or ratio not in simulation.RATIOS
            or resolution not in simulation.RESOLUTIONS
            or request.POST.get("model") != "kling"
        ):
            raise ValueError(
                "Check the prompt, model, duration, aspect ratio, and resolution."
            )
        if "image" in request.FILES:
            thumb = thumbnail(request.FILES["image"])
        else:
            old = Generation.objects.filter(
                owner=request.user,
                pk=valid_uuid(request.POST.get("reuse")),
                thumb_expires__gt=timezone.now(),
            ).first()
            if not old or not old.thumbnail:
                raise ValueError("Choose an image to get started.")
            thumb = bytes(old.thumbnail)
    except (ValueError, TypeError) as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    job, _ = Generation.objects.get_or_create(
        owner=request.user,
        request_id=key,
        defaults={
            "prompt": prompt,
            "duration": duration,
            "ratio": ratio,
            "resolution": resolution,
            "thumbnail": thumb,
            "thumb_expires": timezone.now() + timedelta(days=cfg.thumbnail_days),
        },
    )
    return JsonResponse({"id": str(job.pk)})


@login_required
@never_cache
def job_state(request, pk):
    simulation.synchronize()
    job = get_object_or_404(Generation, pk=pk, owner=request.user)
    return JsonResponse({"status": job.status, "error": job.error})


@login_required
@never_cache
def media(request, pk, kind):
    simulation.synchronize()
    job = get_object_or_404(Generation, pk=pk, owner=request.user)
    if kind == "image" and job.thumbnail:
        return HttpResponse(bytes(job.thumbnail), content_type="image/webp")
    if kind in ("video", "download") and job.status == "completed":
        path = simulation.sample_path(job.ratio, job.duration, job.resolution)
        if path.is_file():
            return FileResponse(
                path.open("rb"),
                content_type="video/mp4",
                as_attachment=kind == "download",
                filename=f"simulation-{job.pk}.mp4",
            )
    raise Http404("Media is unavailable.")


@login_required
def history(request):
    simulation.synchronize()
    jobs = Generation.objects.filter(owner=request.user).defer("thumbnail")
    q = request.GET.get("q", "")
    state = request.GET.get("status", "")
    if q:
        jobs = jobs.filter(prompt__icontains=q)
    if state in ("queued", "processing", "completed", "failed"):
        jobs = jobs.filter(status=state)
    return render(
        request,
        "studio/history.html",
        {
            "page": "history",
            "items": Paginator(jobs, 12).get_page(request.GET.get("p")),
            "q": q,
            "state": state,
        },
    )


@login_required
@require_POST
def delete_job(request, pk):
    get_object_or_404(Generation, pk=pk, owner=request.user).delete()
    messages.success(request, "Generation deleted.")
    return redirect("history")


@login_required
def library(request):
    q = request.GET.get("q", "")
    prompts = Prompt.objects.filter(owner=request.user).filter(
        Q(title__icontains=q) | Q(body__icontains=q) | Q(category__icontains=q)
    )
    return render(
        request,
        "studio/library.html",
        {
            "page": "library",
            "items": Paginator(prompts, 12).get_page(request.GET.get("p")),
            "q": q,
        },
    )


@login_required
def edit_prompt(request, pk=None):
    obj = get_object_or_404(Prompt, owner=request.user, pk=pk) if pk else None
    form = PromptForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.owner = request.user
        obj.save()
        messages.success(request, "Prompt saved.")
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"id": obj.pk, "title": obj.title, "body": obj.body})
        return redirect("library")
    return render(
        request,
        "studio/form.html",
        {
            "title": "Edit prompt" if pk else "Save prompt",
            "form": form,
            "page": "library",
        },
    )


@login_required
@require_POST
def delete_prompt(request, pk):
    get_object_or_404(Prompt, owner=request.user, pk=pk).delete()
    return redirect("library")


@login_required
def account_settings(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        update_session_auth_hash(request, form.save())
        messages.success(request, "Password updated.")
        return redirect("settings")
    return render(
        request,
        "studio/form.html",
        {"title": "Account settings", "form": form, "page": "settings"},
    )


@admin_only
@never_cache
def admin_panel(request):
    cfg = Preferences.current()
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "settings":
                days = int(request.POST.get("days", 0))
                name = request.POST.get("name", "").strip()
                if not 1 <= days <= 30 or not 1 <= len(name) <= 80:
                    raise ValueError(
                        "Enter a studio name and a retention period of 1–30 days."
                    )
                cfg.name, cfg.thumbnail_days = name, days
                cfg.generation_enabled = "enabled" in request.POST
                cfg.save(update_fields=["name", "thumbnail_days", "generation_enabled"])
            elif action == "provider":
                key = request.POST.get("key", "").strip()
                model = request.POST.get("model", "").strip()
                if len(model) > 100 or len(key) > 4096:
                    raise ValueError("The configuration is too long.")
                if key:
                    if not key.isascii() or not key.isprintable():
                        raise ValueError("Check the API key format.")
                    cfg.encrypted_key = kling.encrypt_key(key)
                cfg.provider_model, cfg.connection = model, "Not tested"
                cfg.save(
                    update_fields=["encrypted_key", "provider_model", "connection"]
                )
            elif action == "test":
                if not cfg.encrypted_key:
                    raise ValueError("Save an API key first.")
                if not cache.add("kling-test", True, 2):
                    raise ValueError("Try again in a few seconds.")
                cfg.connection = kling.test_connection(cfg.encrypted_key)
                cfg.save(update_fields=["connection"])
            elif action == "remove":
                cfg.encrypted_key, cfg.provider_model, cfg.connection = (
                    "",
                    "",
                    "Not tested",
                )
                cfg.save(
                    update_fields=["encrypted_key", "provider_model", "connection"]
                )
            messages.success(
                request, "Settings saved." if action != "test" else cfg.connection
            )
        except ValueError as exc:
            messages.error(request, str(exc))
        return redirect("admin-panel")
    simulation.synchronize()
    jobs = Generation.objects.all()
    return render(
        request,
        "studio/admin.html",
        {
            "page": "admin",
            "cfg": cfg,
            "base_url": kling.BASE_URL,
            "users": User.objects.order_by("username"),
            "total": jobs.count(),
            "completed": jobs.filter(status="completed").count(),
            "failed": jobs.filter(status="failed").count(),
            "active": User.objects.filter(is_active=True).count(),
            "activity": jobs.select_related("owner")[:6],
        },
    )


@admin_only
def edit_user(request, pk=None):
    obj = get_object_or_404(User, pk=pk) if pk else None
    form = AccountForm(
        request.POST or None,
        account=obj,
        initial={
            "username": obj.username,
            "email": obj.email,
            "role": "admin" if obj.is_superuser else "member",
            "active": obj.is_active,
        }
        if obj
        else {},
    )
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        if obj == request.user and (not data["active"] or data["role"] != "admin"):
            form.add_error(
                None,
                "Your current administrator account must stay active with the admin role.",
            )
        else:
            account = form.save()
            if account == request.user:
                update_session_auth_hash(request, account)
            messages.success(request, "Account saved.")
            return redirect("admin-panel")
    return render(
        request,
        "studio/form.html",
        {
            "title": "Edit user" if obj else "Add user",
            "form": form,
            "page": "admin",
        },
    )


@admin_only
@require_POST
def delete_user(request, pk):
    if pk != request.user.pk:
        get_object_or_404(User, pk=pk).delete()
        messages.success(request, "Account and personal data deleted.")
    return redirect("admin-panel")
