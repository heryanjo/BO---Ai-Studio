from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from studio.models import Generation

DURATIONS = (5, 10, 15)
RATIOS = ("landscape", "portrait")


def sample_path(ratio, duration):
    if ratio not in RATIOS or duration not in DURATIONS:
        raise ValueError("Format simulasi tidak valid.")
    return settings.DATA / "samples" / f"{ratio}-{duration}.mp4"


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
    for ratio, duration in ready.order_by().values_list("ratio", "duration").distinct():
        matching = ready.filter(ratio=ratio, duration=duration)
        if sample_path(ratio, duration).is_file():
            matching.update(status="completed")
        else:
            matching.update(
                status="failed",
                error="Sampel MP4 belum tersedia. Hubungi admin studio.",
            )
    Generation.objects.filter(thumb_expires__lte=now, thumbnail__isnull=False).exclude(
        status__in=["queued", "processing"]
    ).update(thumbnail=None)
