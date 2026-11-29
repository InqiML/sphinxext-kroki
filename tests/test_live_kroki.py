"""The facts the response checks rest on, checked against kroki.io itself.

These run only when KROKI_LIVE_TESTS=1, because they need the network and a third-party service.
"""

from __future__ import annotations

import os
import urllib.error
import urllib.request

import pytest

from sphinxext.kroki import __version__
from sphinxext.kroki.render import RenderError, render

pytestmark = pytest.mark.skipif(
    os.environ.get("KROKI_LIVE_TESTS") != "1",
    reason="set KROKI_LIVE_TESTS=1 to render through kroki.io",
)

SERVER = "https://kroki.io"
CASES = [
    ("mermaid", "svg", "graph TD; A-->B", b"<svg"),
    ("mermaid", "png", "graph TD; A-->B", b"\x89PNG\r\n\x1a\n"),
    ("plantuml", "pdf", "@startuml\nA -> B\n@enduml\n", b"%PDF-"),
    ("excalidraw", "svg", '{"type":"excalidraw","version":2,"elements":[]}', b"<svg"),
]


@pytest.mark.parametrize(
    ("diagram_type", "output_format", "source", "start"),
    CASES,
    ids=[f"{diagram_type}-{output_format}" for diagram_type, output_format, _, _ in CASES],
)
def test_kroki_io_renders(tmp_path, diagram_type, output_format, source, start):
    # render() itself fails unless the content type is the format's MIME type.
    data = render(
        diagram_type, output_format, source, server=SERVER, cache_dir=tmp_path, timeout=30
    ).read_bytes()

    if output_format == "svg":
        assert start in data[:2000]
    else:
        assert data.startswith(start)


def post(path, source, user_agent=f"sphinxext-kroki/{__version__}"):
    """POST to Kroki without render(), which does not expose a status, headers or an error's type.

    With user_agent=None, urllib sends its own default.
    """
    headers = {"Content-Type": "text/plain; charset=utf-8"}
    if user_agent is not None:
        headers["User-Agent"] = user_agent
    request = urllib.request.Request(
        f"{SERVER}{path}", data=source.encode(), method="POST", headers=headers
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers, error.read()


def test_a_syntax_error_is_a_plain_text_400(tmp_path):
    with pytest.raises(RenderError, match=r"^HTTP 400:\nSyntaxError: Parse error on line 2:"):
        render("mermaid", "svg", "graph TD; A-->", server=SERVER, cache_dir=tmp_path, timeout=30)

    status, headers, body = post("/mermaid/svg", "graph TD; A-->")
    assert status == 400
    assert headers.get_content_type() == "text/plain"
    assert headers["Content-Length"] == str(len(body))


def test_a_jpeg_is_a_200_with_a_content_length():
    status, headers, body = post("/graphviz/jpeg", "digraph { a -> b }")

    assert status == 200
    assert headers.get_content_type() == "image/jpeg"
    assert headers["Content-Length"] == str(len(body))
    assert body.startswith(b"\xff\xd8")


def test_kroki_io_refuses_pythons_default_user_agent():
    status, _, _ = post("/mermaid/svg", "graph TD; A-->B", user_agent=None)

    assert status == 403


def test_plain_http_is_a_redirect_that_is_not_followed(tmp_path):
    with pytest.raises(RenderError, match="HTTP 301: redirected to https://kroki.io/mermaid/svg"):
        render(
            "mermaid",
            "svg",
            "graph TD; A-->B",
            server="http://kroki.io",
            cache_dir=tmp_path,
            timeout=30,
        )
