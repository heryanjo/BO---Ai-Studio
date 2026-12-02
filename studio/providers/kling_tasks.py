"""Offline-tested adapter for the documented Kling 3.0 API.
No application route instantiates this adapter. The deployment's paid workflow
must be verified and approved separately before it can be connected to a worker.
"""

import base64
import json
from io import BytesIO
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from uuid import UUID

from PIL import Image

from .kling import BASE_URL, NoRedirect


class KlingTasks:
    model = "kling-3.0"
    durations = range(3, 16)
    statuses = {
        "submitted": "queued",
        "processing": "processing",
        "succeeded": "completed",
        "failed": "failed",
    }

    def __init__(self, model, token):
        if model != self.model or not token:
            raise ValueError(
                "The model configuration or credentials have not been verified."
            )
        self.token = token
        self.transport = build_opener(NoRedirect())

    def request(self, path, body=None):
        request = Request(
            BASE_URL + path,
            headers={
                "Authorization": "Bearer " + self.token,
                "Content-Type": "application/json",
            },
            data=json.dumps(body).encode() if body is not None else None,
        )
        with self.transport.open(request, timeout=30) as response:
            result = json.load(response)
        if result.get("code") != 0:
            raise ValueError("The provider rejected the request.")
        return result["data"]

    def create_video_task(
        self,
        request_id: UUID,
        image: bytes,
        prompt: str,
        duration: int,
        resolution: str = "720p",
    ):
        if (
            not prompt.strip()
            or len(prompt) > 3072
            or duration not in self.durations
            or resolution not in ("720p", "1080p")
        ):
            raise ValueError(
                "The prompt, duration, or resolution is unsupported by this model."
            )
        if len(image) > 50_000_000:
            raise ValueError("The image exceeds the provider size limit.")
        with Image.open(BytesIO(image), formats=["JPEG", "PNG"]) as frame:
            if min(frame.size) < 300 or not 0.4 <= frame.width / frame.height <= 2.5:
                raise ValueError("The image dimensions are unsupported by this model.")
            frame.verify()
        return self.request(
            "/image-to-video/" + self.model,
            {
                "contents": [
                    {"type": "prompt", "text": prompt},
                    {
                        "type": "first_frame",
                        "url": base64.b64encode(image).decode("ascii"),
                    },
                ],
                "settings": {"duration": duration, "resolution": resolution},
                "options": {"external_task_id": str(request_id)},
            },
        )

    def get_task_status(self, request_id: UUID):
        """Recover by stable external ID before considering any repeat submission."""
        rows = self.request(
            "/tasks?" + urlencode({"external_task_ids": str(request_id)})
        )
        row = next((r for r in rows if r.get("external_id") == str(request_id)), None)
        if row is None:
            return None
        return {
            "task_id": row["id"],
            "status": self.statuses[row["status"]],
            "video_url": next(
                (o["url"] for o in row.get("outputs", []) if o.get("type") == "video"),
                None,
            ),
        }
