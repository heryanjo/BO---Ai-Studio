from datetime import timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from PIL import Image

from .models import Generation, Preferences, Prompt
from .providers import kling, simulation
from .providers.kling_tasks import KlingTasks


def picture():
    output = BytesIO()
    Image.new("RGB", (320, 320), "teal").save(output, "PNG")
    return output.getvalue()


class StudioTests(TestCase):
    def setUp(self):
        self.member = User.objects.create_user("artist")
        self.admin = User.objects.create_superuser("director")
        self.client.force_login(self.member)

    def submit(self, key=None, resolution="720p"):
        return self.client.post(
            "/generate/",
            {
                "request_id": key or uuid4(),
                "prompt": "Slow pan",
                "duration": "10",
                "model": "kling",
                "ratio": "portrait",
                "resolution": resolution,
                "image": SimpleUploadedFile("source.png", picture(), "image/png"),
            },
        )

    def test_private_pages_and_mutation_csrf(self):
        guest = Client()
        for url in ("/", "/history/", "/prompts/", "/settings/", "/admin/"):
            self.assertEqual(guest.get(url).status_code, 302)
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.admin)
        self.assertEqual(strict.post("/admin/", {"action": "remove"}).status_code, 403)
        self.assertEqual(self.client.get("/admin/").status_code, 403)

    def test_simulation_deduplicates_and_recovers(self):
        with TemporaryDirectory() as folder, override_settings(DATA=Path(folder)):
            path = simulation.sample_path("portrait", 10, "720p")
            path.parent.mkdir()
            path.write_bytes(b"test fixture only")
            key = uuid4()
            with patch(
                "urllib.request.OpenerDirector.open",
                side_effect=AssertionError("Unexpected network request"),
            ):
                first = self.submit(key)
                self.assertEqual(first.status_code, 200)
                self.assertEqual(first.json(), self.submit(key).json())
                job = Generation.objects.get()
                self.assertEqual(job.resolution, "720p")
                self.assertEqual(job.status, "queued")
                Generation.objects.update(created=timezone.now() - timedelta(seconds=4))
                simulation.synchronize()
                job.refresh_from_db()
                self.assertEqual(job.status, "processing")
                self.client.logout()
                Generation.objects.update(created=timezone.now() - timedelta(minutes=1))
                simulation.synchronize()
                self.client.force_login(self.member)
                self.assertEqual(
                    self.client.get(f"/jobs/{job.pk}/").json()["status"], "completed"
                )
                self.assertEqual(
                    self.client.get(f"/media/{job.pk}/download/").status_code, 200
                )
                self.assertContains(self.client.get(f"/?reuse={job.pk}"), "Slow pan")
                self.client.force_login(self.admin)
                for kind in ("video", "image", "download"):
                    self.assertEqual(
                        self.client.get(f"/media/{job.pk}/{kind}/").status_code, 404
                    )
                self.assertEqual(
                    self.client.post(f"/jobs/{job.pk}/delete/").status_code, 404
                )

    def test_failed_sample_and_expired_image_keep_history(self):
        self.submit()
        with TemporaryDirectory() as folder, override_settings(DATA=Path(folder)):
            Generation.objects.update(
                created=timezone.now() - timedelta(days=2),
                thumb_expires=timezone.now() - timedelta(days=1),
            )
            simulation.synchronize()
            job = Generation.objects.get()
            self.assertEqual(job.status, "failed")
            self.assertIsNone(job.thumbnail)
            self.assertContains(self.client.get("/history/"), "expired")

    def test_resolution_validation_reuse_and_download(self):
        for value in ("", "4k", "1080", "../1080p"):
            self.assertEqual(self.submit(resolution=value).status_code, 400)
        with TemporaryDirectory() as folder, override_settings(DATA=Path(folder)):
            path = simulation.sample_path("portrait", 10, "1080p")
            path.parent.mkdir()
            path.write_bytes(b"1080p test fixture")
            result = self.submit(resolution="1080p")
            job = Generation.objects.get(pk=result.json()["id"])
            Generation.objects.filter(pk=job.pk).update(
                created=timezone.now() - timedelta(minutes=1)
            )
            response = self.client.get(f"/?reuse={job.pk}")
            self.assertContains(response, 'value="1080p" checked')
            self.assertContains(response, 'name="resolution" value="1080p"')
            self.assertContains(self.client.get("/history/"), "1080p")
            download = self.client.get(f"/media/{job.pk}/download/")
            self.assertEqual(
                b"".join(download.streaming_content), b"1080p test fixture"
            )

    def test_legacy_simulation_uses_original_sample(self):
        self.submit()
        job = Generation.objects.get()
        Generation.objects.update(resolution="", status="completed")
        with TemporaryDirectory() as folder, override_settings(DATA=Path(folder)):
            path = simulation.sample_path("portrait", 10)
            path.parent.mkdir()
            path.write_bytes(b"legacy test fixture")
            response = self.client.get(f"/media/{job.pk}/download/")
            self.assertEqual(
                b"".join(response.streaming_content), b"legacy test fixture"
            )
            self.assertContains(self.client.get(f"/?view={job.pk}"), "Original sample")

    def test_prompt_persistence_and_ownership(self):
        self.client.post(
            "/prompts/new/",
            {"title": "Orbit", "category": "Kamera", "body": "Arc left"},
        )
        prompt = Prompt.objects.get()
        self.client.logout()
        self.client.force_login(self.member)
        self.assertContains(self.client.get(f"/?apply={prompt.pk}"), "Arc left")
        self.client.post(
            f"/prompts/{prompt.pk}/", {"title": "Orbit", "body": "Tilt up"}
        )
        self.assertContains(self.client.get("/prompts/?q=Tilt"), "Tilt up")
        self.client.force_login(self.admin)
        self.assertNotContains(self.client.get("/prompts/"), "Tilt up")
        self.assertEqual(
            self.client.post(f"/prompts/{prompt.pk}/delete/").status_code, 404
        )

    def test_admin_masks_key_and_pauses_generations(self):
        self.client.force_login(self.admin)
        key = str(uuid4())
        self.client.post(
            "/admin/", {"action": "provider", "model": "kling-3.0", "key": key}
        )
        self.assertNotContains(self.client.get("/admin/"), key)
        self.assertNotEqual(Preferences.current().encrypted_key, key)
        with patch.object(kling, "test_connection", return_value="Connected"):
            self.client.post("/admin/", {"action": "test"})
        self.assertEqual(Preferences.current().connection, "Connected")
        self.client.post("/admin/", {"action": "settings", "name": "Studio", "days": 2})
        self.client.force_login(self.member)
        self.assertEqual(self.submit().status_code, 403)

    def test_accounts_and_password_reset(self):
        self.client.force_login(self.admin)
        first = str(uuid4())
        self.client.post(
            "/admin/users/new/",
            {
                "username": "newuser",
                "email": "artist@example.org",
                "password": first,
                "role": "member",
                "active": "on",
            },
        )
        created = User.objects.get(username="newuser")
        self.assertTrue(created.check_password(first))
        second = str(uuid4())
        self.client.post(
            f"/admin/users/{created.pk}/",
            {
                "username": "newuser",
                "email": "artist@example.org",
                "password": second,
                "role": "member",
                "active": "on",
            },
        )
        self.client.logout()
        response = self.client.post(
            "/login/", {"identity": "artist@example.org", "password": second}
        )
        self.assertRedirects(response, "/")
        self.assertEqual(self.client.get("/admin/").status_code, 403)

    def test_invalid_inputs(self):
        res = self.client.post(
            "/generate/",
            {
                "request_id": uuid4(),
                "prompt": "test",
                "ratio": "portrait",
                "duration": "10",
                "model": "kling",
                "image": SimpleUploadedFile("bad.png", b"wrong", "image/png"),
            },
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(Generation.objects.exists())

    def test_adapter_offline_contract(self):
        key = uuid4()
        adapter = KlingTasks("kling-3.0", str(uuid4()))
        with patch.object(adapter, "request", return_value={"id": "mock"}) as mock:
            adapter.create_video_task(key, picture(), "Orbit", 10, resolution="1080p")
            path, body = mock.call_args.args
            self.assertEqual(path, "/image-to-video/kling-3.0")
            self.assertEqual(body["options"]["external_task_id"], str(key))
            self.assertEqual(body["settings"]["resolution"], "1080p")
        with patch.object(
            adapter,
            "request",
            return_value=[
                {
                    "id": "mock",
                    "external_id": str(key),
                    "status": "succeeded",
                    "outputs": [
                        {"type": "video", "url": "https://example.invalid/sample"}
                    ],
                }
            ],
        ):
            self.assertEqual(adapter.get_task_status(key)["status"], "completed")
