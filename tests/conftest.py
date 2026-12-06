"""Provide the shared fixtures, among them a fake Kroki server that replays scripted answers."""

from __future__ import annotations

import http.server
import re
import textwrap
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from email.message import Message
from pathlib import Path

import pytest
from sphinx.testing.util import SphinxTestApp

FILES = {
    "svg": ("image/svg+xml", b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>'),
    "png": ("image/png", b"\x89PNG\r\n\x1a\nfake png"),
    "pdf": ("application/pdf", b"%PDF-1.7\nfake pdf"),
    "jpeg": ("image/jpeg", b"\xff\xd8\xff\xe0fake jpeg"),
}
"""By default, the fake server answers each output format with this file.

It appends the request path to the file.
"""

KEY = r"[0-9a-f]{64}"
"""This pattern matches a cache key in a file name, which is a SHA-256 digest in hexadecimal."""


@dataclass
class Answer:
    """An answer that a test scripts for the fake server."""

    status: int
    content_type: str
    body: bytes
    headers: dict[str, str] = field(default_factory=dict)
    # A Content-Length that differs from the length of the body cuts the body off.
    content_length: int | None = None
    delay: float = 0.0  # The server waits this many seconds before it answers.


@dataclass
class Request:
    """A request that the fake server received.

    ``headers`` stays a ``Message``, which looks names up without regard to case. That matters
    because urllib sends ``Content-type`` and ``User-agent``.
    """

    path: str
    headers: Message
    body: bytes


class FakeKroki:
    """A local stand-in for a Kroki server.

    By default it answers ``/<type>/<format>`` with a valid file of that format, followed by the
    request path, so that two diagrams never share a file. ``answer()`` scripts another answer.
    """

    def __init__(self) -> None:
        self.answers: dict[str, Answer] = {}
        self.requests: list[Request] = []
        self.url = ""

    def answer(self, path: str, answer: Answer) -> None:
        self.answers[path] = answer

    def answer_for(self, path: str) -> Answer:
        if path in self.answers:
            return self.answers[path]
        content_type, body = FILES[path.rsplit("/", 1)[-1]]
        return Answer(200, content_type, body + path.encode())


def _handler(fake: FakeKroki) -> type[http.server.BaseHTTPRequestHandler]:
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            fake.requests.append(Request(self.path, self.headers, body))
            answer = fake.answer_for(self.path)
            time.sleep(answer.delay)
            self.send_response(answer.status)
            self.send_header("Content-Type", answer.content_type)
            length = (
                answer.content_length if answer.content_length is not None else len(answer.body)
            )
            self.send_header("Content-Length", str(length))
            for name, value in answer.headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(answer.body)

        def log_message(self, format: str, *args: object) -> None:
            pass

    return Handler


@pytest.fixture
def kroki() -> Iterator[FakeKroki]:
    fake = FakeKroki()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _handler(fake))
    # shutdown() waits for the next poll, and the default interval of 0.5 s would slow down every
    # teardown.
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    thread.start()
    fake.url = f"http://127.0.0.1:{server.server_address[1]}"
    yield fake
    server.shutdown()
    server.server_close()


FENCE = "`" * 3
"""The test files write MyST's code fence with this constant, not in their own literals."""

REST_CONF = 'project = "kroki-tests"\nextensions = ["sphinxext.kroki"]\nnumfig = True\n'
MYST_CONF = (
    'project = "kroki-tests"\nextensions = ["myst_parser", "sphinxext.kroki"]\nnumfig = True\n'
)


def write_project(srcdir: Path, conf: str, pages: dict[str, str | bytes]) -> Path:
    """Write conf.py and the pages, dedenting text and writing bytes unchanged."""
    srcdir.mkdir(parents=True, exist_ok=True)
    (srcdir / "conf.py").write_text(conf, encoding="utf-8")
    for name, content in pages.items():
        path = srcdir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(textwrap.dedent(content).lstrip("\n"), encoding="utf-8")
    return srcdir


@pytest.fixture
def build(kroki):
    """Yield a function that builds a project with SphinxTestApp.

    The build runs against the fake Kroki server unless the caller overrides ``kroki_url``.
    """
    apps = []

    def run(srcdir: Path, builder: str = "html", **overrides):
        app = SphinxTestApp(
            builder,
            srcdir=srcdir,
            confoverrides={"kroki_url": kroki.url, **overrides},
        )
        apps.append(app)
        app.build()
        return app

    yield run
    for app in apps:
        app.cleanup()


PICTURE = re.compile(
    rf'<picture(?: id="[^"]*")?><source srcset="_images/({KEY})\.svg" type="image/svg\+xml" />'
    rf'<img [^>]*class="[^"]*\bno-scaled-link\b[^"]*"[^>]*src="_images/({KEY})\.png"[^>]*/>\s*</picture>'
)
"""This pattern matches the <picture> that an HTML builder writes.

The SVG <source> comes first and the PNG <img> second. The two groups are the cache keys of the
two images. A label before the diagram puts an ``id`` on the ``<picture>``."""
