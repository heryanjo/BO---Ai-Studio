"""Credential checks only. Every outgoing request targets the official account API."""

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings

BASE_URL = "https://api-singapore.klingai.com"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def encrypt_key(value):
    return Fernet(settings.ENCRYPTION_KEY).encrypt(value.encode()).decode()


def test_connection(ciphertext):
    now = int(time.time() * 1000)
    url = f"{BASE_URL}/account/costs?start_time={now - 60000}&end_time={now}"
    try:
        token = Fernet(settings.ENCRYPTION_KEY).decrypt(ciphertext.encode()).decode()
    except InvalidToken:
        return "Periksa kunci enkripsi server"
    req = Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with build_opener(NoRedirect()).open(req, timeout=8) as response:
            payload = json.load(response)
        if isinstance(payload, dict) and payload.get("code") == 0:
            data = payload.get("data")
            if isinstance(data, dict) and data.get("code") == 0:
                return "Terhubung"
        return "Ditolak oleh provider"
    except HTTPError as exc:
        return {
            401: "Kredensial ditolak",
            403: "Akses ditolak",
            429: "Batas permintaan tercapai",
        }.get(exc.code, "Provider tidak tersedia")
    except (URLError, TimeoutError, ValueError):
        return "Koneksi gagal"
