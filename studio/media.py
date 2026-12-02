import warnings
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 10 * 1024 * 1024


def thumbnail(upload):
    if not upload or upload.size > MAX_BYTES:
        raise ValueError("Choose a JPG, PNG, or WebP image up to 10 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as original:
                if original.width * original.height > 25_000_000:
                    raise ValueError("The image exceeds 25 megapixels.")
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
        raise ValueError("The image is damaged or its format is unsupported.") from exc
