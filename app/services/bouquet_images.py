from pathlib import Path


IMAGE_DIR = Path(__file__).resolve().parents[1] / "static" / "images"
DEFAULT_IMAGE = "default-bouquet.svg"


def bouquet_image_url(image: str | None) -> str:
    """Return a safe URL for an image in app/static/images, or the fallback."""
    if image:
        filename = Path(image.replace("\\", "/")).name
        if filename and (IMAGE_DIR / filename).is_file():
            return f"/static/images/{filename}"
    return f"/static/images/{DEFAULT_IMAGE}"
