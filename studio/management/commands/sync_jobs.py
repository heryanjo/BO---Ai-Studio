import time

from django.core.management.base import BaseCommand

from studio.providers.simulation import synchronize


class Command(BaseCommand):
    help = "Advance durable simulation jobs and expire thumbnails."

    def add_arguments(self, parser):
        parser.add_argument("--watch", action="store_true")

    def handle(self, *args, **options):
        while True:
            synchronize()
            if not options["watch"]:
                return
            time.sleep(2)
