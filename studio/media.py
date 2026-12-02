import warnings
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 10 * 1024 * 1024


def thumbnail(upload):
    if not upload or upload.size > MAX_BYTES:
        raise ValueError("Pilih JPG, PNG, atau WebP hingga 10 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as original:
                if original.width * original.height > 25_000_000:
                    raise ValueError("Resolusi gambar melebihi 25 megapiksel.")
                frame = ImageOps.exif_transpose(original)
                frame.thumbnail((500, 500))
                result = BytesIO()
                frame.convert("RGB").save(result, "WEBP", quality=78)
                return result.getvalue()
    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise ValueError("Gambar rusak atau format tidak didukung.") from exc
