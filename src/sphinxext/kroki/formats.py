"""The MIME type Kroki answers each output format with."""

from __future__ import annotations

MIME_TYPES: dict[str, str] = {
    "svg": "image/svg+xml",
    "png": "image/png",
    "pdf": "application/pdf",
    "jpeg": "image/jpeg",
}
"""Each output format, and the MIME type Kroki answers it with."""
