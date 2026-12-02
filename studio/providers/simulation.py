from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from studio.models import Generation

DURATIONS = (5, 10, 15)
RATIOS = ("landscape", "portrait")
RESOLUTIONS = ("720p", "1080p")


def sample_path(ratio, duration, resolution=""):
    if (
        ratio not in RATIOS
        or duration not in DURATIONS
        or resolution not in ("", *RESOLUTIONS)
    ):
        raise ValueError("Invalid simulation format.")
    suffix = f"-{resolution}" if resolution else ""
    return settings.DATA / "samples" / f"{ratio}-{duration}{suffix}.mp4"


def synchronize():
    """Reconcile persisted deadlines, including after a server restart."""
    now = timezone.now()
    Generation.objects.filter(
        provider="simulation", status="queued", created__lte=now - timedelta(seconds=2)
    ).update(status="processing")
    ready = Generation.objects.filter(
        provider="simulation",
        status="processing",
        created__lte=now - timedelta(seconds=8),
    )
    for ratio, duration, resolution in (
        ready.order_by().values_list("ratio", "duration", "resolution").distinct()
    ):
        matching = ready.filter(ratio=ratio, duration=duration, resolution=resolution)
        if sample_path(ratio, duration, resolution).is_file():
            matching.update(status="completed")
        else:
            matching.update(
                status="failed",
                error="The sample MP4 is unavailable. Contact your studio administrator.",
            )
    Generation.objects.filter(thumb_expires__lte=now, thumbnail__isnull=False).exclude(
        status__in=["queued", "processing"]
    ).update(thumbnail=None)
