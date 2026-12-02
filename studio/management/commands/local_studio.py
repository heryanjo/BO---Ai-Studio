import html
import subprocess
import sys
import webbrowser
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from waitress import create_server

from config.wsgi import application
from studio.bootstrap import invitation


class Command(BaseCommand):
    help = "Launch the private local studio and its durable job worker."

    def add_arguments(self, parser):
        parser.add_argument("--port", type=int, default=8765)
        parser.add_argument("--no-browser", action="store_true")

    def handle(self, *args, **options):
        if settings.PRODUCTION:
            raise CommandError("Use the production WSGI process.")
        port = options["port"]
        url = f"http://127.0.0.1:{port}/"
        server = create_server(
            application,
            host="127.0.0.1",
            port=port,
            max_request_body_size=12 * 1024 * 1024,
        )
        if not User.objects.exists():
            url += "first-admin/?" + urlencode({"token": invitation()})
        launch = settings.DATA / "buka-studio.html"
        launch.write_text(
            '<!doctype html><meta charset="utf-8"><meta name="referrer" content="no-referrer">'
            '<meta http-equiv="refresh" content="0;url='
            + html.escape(url, quote=True)
            + '"><a href="'
            + html.escape(url, quote=True)
            + '">Buka studio</a>',
            encoding="utf-8",
        )
        worker = subprocess.Popen(
            [
                sys.executable,
                str(settings.BASE_DIR / "manage.py"),
                "sync_jobs",
                "--watch",
            ]
        )
        self.stdout.write(f"Studio: http://127.0.0.1:{port}/")
        self.stdout.write(f"Akses pertama: {launch}")
        try:
            if not options["no_browser"]:
                webbrowser.open(launch.as_uri())
            server.run()
        finally:
            server.close()
            worker.terminate()
            worker.wait()
