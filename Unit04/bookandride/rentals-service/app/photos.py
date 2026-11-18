"""
Photo storage (see docs/adr/ADR-003-photos.md).

The image FILE goes to a file server: a Docker volume served by the NGINX gateway on /photos/.
The DATABASE only stores its access point (photo_url), e.g. "/photos/books/book-1-3f9a0c2e1b7d.jpg".
photo_url can also be an external URL ("https://...") given by the client.
"""
import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

PHOTOS_DIR = Path(os.getenv("PHOTOS_DIR", "./photos"))     # volume mounted by docker compose
PHOTOS_URL = os.getenv("PHOTOS_URL", "/photos")             # public prefix served by the gateway
MAX_PHOTO_BYTES = int(os.getenv("MAX_PHOTO_MB", "5")) * 1024 * 1024

# accepted types -> file extension and "magic bytes" (the real start of the file)
ALLOWED = {
    "image/jpeg": (".jpg", b"\xff\xd8\xff"),
    "image/png": (".png", b"\x89PNG\r\n\x1a\n"),
    "image/webp": (".webp", b"RIFF"),
}


def save_photo(file: UploadFile, folder: str, prefix: str) -> str:
    """Validate the upload, write it to PHOTOS_DIR/<folder>/ and return its public URL."""
    if file.content_type not in ALLOWED:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                            "Photo must be JPEG, PNG or WebP")
    ext, magic = ALLOWED[file.content_type]
    data = file.file.read(MAX_PHOTO_BYTES + 1)
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            f"Photo larger than {MAX_PHOTO_BYTES // (1024 * 1024)} MB")
    # never trust the Content-Type sent by the client: check the content itself
    if not data.startswith(magic) or (ext == ".webp" and data[8:12] != b"WEBP"):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                            "File content is not a valid image")
    # unique name: a new photo gets a new URL, so browsers and caches never show the old one
    name = f"{prefix}-{uuid.uuid4().hex[:12]}{ext}"
    target = PHOTOS_DIR / folder
    target.mkdir(parents=True, exist_ok=True)
    (target / name).write_bytes(data)
    return f"{PHOTOS_URL}/{folder}/{name}"


def delete_photo(url: str | None) -> None:
    """Delete a file WE stored. External URLs are only references: nothing to delete."""
    if not url or not url.startswith(PHOTOS_URL + "/"):
        return
    path = (PHOTOS_DIR / url[len(PHOTOS_URL) + 1:]).resolve()
    if PHOTOS_DIR.resolve() not in path.parents:       # refuse anything outside PHOTOS_DIR
        return
    path.unlink(missing_ok=True)
