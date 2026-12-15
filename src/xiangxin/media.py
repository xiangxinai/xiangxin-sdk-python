"""Media helpers for JSON requests."""

from __future__ import annotations

from base64 import b64encode
from pathlib import Path
from typing import Literal

from typing_extensions import TypedDict


class Asset(TypedDict):
    type: Literal["image", "audio", "video"]
    format: str
    data_base64: str


def asset(source: str | Path | bytes, format: str | None = None) -> Asset:
    """Encode a local file or bytes. Supply the format for raw bytes."""
    path = None if isinstance(source, bytes) else Path(source)
    fmt = (format or (path.suffix if path else "")).lower().lstrip(".")
    kind: Literal["image", "audio", "video"]
    if fmt in ("jpg", "jpeg", "png"):
        kind = "image"
    elif fmt in ("wav", "mp3", "flac"):
        kind = "audio"
    elif fmt in ("mp4", "mov", "webm", "mkv"):
        kind = "video"
    else:
        raise ValueError("Missing or unsupported media format")
    data = source if isinstance(source, bytes) else Path(source).read_bytes()
    if not data:
        raise ValueError("Empty media file")
    return {"type": kind, "format": fmt, "data_base64": b64encode(data).decode("ascii")}
