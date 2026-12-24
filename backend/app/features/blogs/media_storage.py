"""Saving and serving blog photos and videos on local disk.

Uploads are identified by their bytes, never by the filename or the browser's
content type: a file that is not a real JPEG, PNG, WebP, MP4, MOV or WebM is
refused. Stored names are random, so one blogger cannot guess another's drafts.
"""

import os
import re
import secrets
from pathlib import Path
from typing import BinaryIO

from app.core.errors import ApplicationError
from app.config import get_settings
from app.domain.models import BlogMediaKind
from app.features.blogs.ports import StoredFile

CHUNK_SIZE = 1024 * 1024
STORAGE_NAME_PATTERN = re.compile(r'^[a-f0-9]{32}\.(jpg|png|webp|mp4|mov|webm)$')

CONTENT_TYPES = {
    'jpg': 'image/jpeg',
    'png': 'image/png',
    'webp': 'image/webp',
    'mp4': 'video/mp4',
    'mov': 'video/quicktime',
    'webm': 'video/webm',
}


def media_root() -> Path:
    root = Path(get_settings().media_root).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def sniff(header: bytes) -> tuple[BlogMediaKind, str] | None:
    """Returns (kind, extension) for a supported file, from its first bytes."""
    if header.startswith(b'\xff\xd8\xff'):
        return BlogMediaKind.IMAGE, 'jpg'
    if header.startswith(b'\x89PNG\r\n\x1a\n'):
        return BlogMediaKind.IMAGE, 'png'
    if header[:4] == b'RIFF' and header[8:12] == b'WEBP':
        return BlogMediaKind.IMAGE, 'webp'
    if header[4:8] == b'ftyp':
        brand = header[8:12]
        return BlogMediaKind.VIDEO, 'mov' if brand == b'qt  ' else 'mp4'
    if header.startswith(b'\x1a\x45\xdf\xa3'):
        return BlogMediaKind.VIDEO, 'webm'
    return None


def save_upload(stream: BinaryIO) -> StoredFile:
    settings = get_settings()
    header = stream.read(32)
    detected = sniff(header)
    if detected is None:
        raise ApplicationError('Upload a JPEG, PNG or WebP photo, or an MP4, MOV or WebM video.', 415)
    kind, extension = detected
    limit_mb = settings.max_image_upload_mb if kind == BlogMediaKind.IMAGE else settings.max_video_upload_mb
    limit = limit_mb * 1024 * 1024

    storage_name = f'{secrets.token_hex(16)}.{extension}'
    target = media_root() / storage_name
    size = 0
    try:
        with target.open('wb') as output:
            chunk = header
            while chunk:
                size += len(chunk)
                if size > limit:
                    label = 'Photos' if kind == BlogMediaKind.IMAGE else 'Videos'
                    raise ApplicationError(f'{label} can be at most {limit_mb} MB.', 413)
                output.write(chunk)
                chunk = stream.read(CHUNK_SIZE)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return StoredFile(storage_name=storage_name, kind=kind, content_type=CONTENT_TYPES[extension], size_bytes=size)


def delete_file(storage_name: str) -> None:
    if STORAGE_NAME_PATTERN.match(storage_name):
        (media_root() / storage_name).unlink(missing_ok=True)


def resolve(storage_name: str) -> Path | None:
    """The file on disk for a stored name, or None if the name is invalid or missing."""
    if not STORAGE_NAME_PATTERN.match(storage_name):
        return None
    path = media_root() / storage_name
    return path if path.is_file() else None


def content_type_for(storage_name: str) -> str:
    return CONTENT_TYPES.get(storage_name.rsplit('.', 1)[-1], 'application/octet-stream')


def parse_range(header: str | None, size: int) -> tuple[int, int] | None:
    """Parses a single `bytes=start-end` range. Returns None for no or unusable range."""
    if not header or not header.startswith('bytes=') or ',' in header:
        return None
    start_text, _, end_text = header[len('bytes='):].strip().partition('-')
    try:
        if start_text == '':
            length = int(end_text)
            if length <= 0:
                return None
            start, end = max(size - length, 0), size - 1
        else:
            start = int(start_text)
            end = int(end_text) if end_text else size - 1
    except ValueError:
        return None
    if start < 0 or start >= size or end < start:
        return None
    return start, min(end, size - 1)


def read_range(path: Path, start: int, end: int):
    """Yields the bytes from start to end (inclusive) in chunks."""
    remaining = end - start + 1
    with path.open('rb') as handle:
        handle.seek(start)
        while remaining > 0:
            chunk = handle.read(min(CHUNK_SIZE, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


def file_size(path: Path) -> int:
    return os.stat(path).st_size


class LocalMediaFiles:
    """Implements the MediaFiles port on the local disk under MEDIA_ROOT."""

    def save_upload(self, stream: BinaryIO) -> StoredFile:
        return save_upload(stream)

    def delete_file(self, storage_name: str) -> None:
        delete_file(storage_name)
