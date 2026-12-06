"""Render one diagram through Kroki, with an atomic cache keyed by the request.

This module needs only the standard library. Sphinx reaches it through the extension, and any
other program may call :func:`render` itself.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import urllib.error
import urllib.request
from http.client import HTTPException
from pathlib import Path

from sphinxext.kroki import __version__
from sphinxext.kroki.formats import MIME_TYPES

_ERROR_TEXT_LIMIT = 2000


class RenderError(Exception):
    """Kroki gave no usable file for a diagram, or the cache could not keep it."""


class CacheWriteError(RenderError):
    """The cache could not keep the file that Kroki sent."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """This handler refuses every redirect.

    To follow a redirect, urllib would turn the POST into a GET, and Kroki's answer would mislead.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def render(
    diagram_type: str,
    output_format: str,
    source: str,
    *,
    server: str,
    cache_dir: Path,
    timeout: float,
) -> Path:
    """Return the file of a diagram rendered by Kroki, rendering it only on a cache miss.

    The cache key is the SHA-256 of the server's address, the diagram type, the output format and
    the diagram source. A file under its final name is always complete, because it is written to a
    unique temporary file first, synced, and then renamed into place.

    Args:
        diagram_type: Kroki's name for the diagram language, such as ``mermaid``.
        output_format: One of ``svg``, ``png``, ``pdf`` and ``jpeg``.
        source: The diagram source.
        server: The Kroki server's address, such as ``https://kroki.io``, with an optional path.
        cache_dir: The cache directory, which is created if it is missing.
        timeout: Seconds to wait for the connection and for each read.

    Returns:
        The path ``<cache_dir>/<cache key>.<output_format>``.

    Raises:
        ValueError: If ``output_format`` is not one of the four output formats.
        RenderError: If Kroki cannot be reached or answers anything but the file.
        CacheWriteError: If the cache file cannot be written. It is a ``RenderError`` too.
    """
    try:
        mime_type = MIME_TYPES[output_format]
    except KeyError:
        known = ", ".join(MIME_TYPES)
        message = f"unknown output format {output_format!r}; expected one of {known}"
        raise ValueError(message) from None
    server = server.rstrip("/")
    key = _cache_key(server, diagram_type, output_format, source)
    target = Path(cache_dir) / f"{key}.{output_format}"
    if target.is_file():
        return target
    body = _fetch(f"{server}/{diagram_type}/{output_format}", source, mime_type, timeout)
    _write_atomically(target, body)
    return target


def _cache_key(server: str, diagram_type: str, output_format: str, source: str) -> str:
    request = {"format": output_format, "server": server, "source": source, "type": diagram_type}
    encoded = json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    # The surrogatepass handler lets a lone surrogate in the source through here. It must reach
    # the request, which refuses it.
    return hashlib.sha256(encoded.encode("utf-8", errors="surrogatepass")).hexdigest()


def _fetch(url: str, source: str, mime_type: str, timeout: float) -> bytes:
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        request = urllib.request.Request(
            url,
            data=source.encode("utf-8"),
            method="POST",
            headers={
                "Content-Type": "text/plain; charset=utf-8",
                "User-Agent": f"sphinxext-kroki/{__version__}",
            },
        )
        with opener.open(request, timeout=timeout) as response:
            status = response.status
            content_type = response.headers.get_content_type()
            body = response.read()
    except urllib.error.HTTPError as error:
        raise RenderError(_http_error_text(error)) from error
    # OSError includes URLError and TimeoutError. ValueError covers an address without a scheme and
    # text that the request line cannot encode (UnicodeEncodeError).
    except (HTTPException, OSError, ValueError) as error:
        raise RenderError(
            f"no usable answer from {url}: {_printable(str(error)).strip()}"
        ) from error
    if status != 200:
        raise RenderError(f"HTTP {status}, not 200")
    if content_type != mime_type:
        content_type = _printable(content_type)
        raise RenderError(f"the answer has content type {content_type}, not {mime_type}")
    if not body:
        raise RenderError("the answer is empty")
    return body


def _http_error_text(error: urllib.error.HTTPError) -> str:
    if 300 <= error.code < 400:
        location = _printable(str(error.headers.get("Location")))
        return f"HTTP {error.code}: redirected to {location}; redirects are not followed"
    try:
        body = error.read()
    except (OSError, HTTPException):
        body = b""
    text = _kroki_error_text(body, error.code)
    return f"HTTP {error.code}:\n{text}" if text else f"HTTP {error.code}"


def _printable(text: str) -> str:
    """Make text from the server safe to print.

    A CRLF becomes a line feed. Tabs and line feeds stay, and every other character that
    ``str.isprintable()`` rejects becomes the replacement character U+FFFD. That method rejects the
    Unicode categories Other and Separator, except the ASCII space. So besides the control
    characters, characters such as a no-break space or a zero-width space are replaced too.

    Otherwise escape sequences and lone carriage returns would reach the terminal that shows the
    message. A replacement, unlike a deletion, keeps a caret line aligned and shows that a
    character was there.
    """
    text = text.replace("\r\n", "\n")
    return "".join(c if c in "\n\t" or c.isprintable() else "�" for c in text)


def _kroki_error_text(body: bytes, status: int) -> str:
    text = _printable(body.decode("utf-8", errors="replace")).strip()
    prefix = f"Error {status}: "
    if text.startswith(prefix):
        text = text[len(prefix) :]
    lines = []
    for line in text.splitlines():
        if line.startswith("    at "):
            break
        lines.append(line)
    return "\n".join(lines).strip()[:_ERROR_TEXT_LIMIT]


def _write_atomically(target: Path, body: bytes) -> None:
    # The mode is 0666 less the umask, as for any file. mkstemp would fix it at 0600.
    temporary = target.parent / f".{secrets.token_hex(16)}.part"
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
    except OSError as error:
        raise CacheWriteError(f"cannot write the cache file {target}: {error}") from error
    try:
        with os.fdopen(descriptor, "wb") as file:
            file.write(body)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, target)
    except OSError as error:
        temporary.unlink(missing_ok=True)
        raise CacheWriteError(f"cannot write the cache file {target}: {error}") from error
