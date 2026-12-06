"""Test the request that render() sends, the answers it accepts, and its cache."""

from __future__ import annotations

import os
import re
import socket
import stat
import threading
from pathlib import Path

import pytest
from conftest import FILES, KEY, Answer

from sphinxext.kroki import __version__
from sphinxext.kroki.render import CacheWriteError, RenderError, render

SOURCE = "digraph { a -> b }"


def run(kroki, cache_dir: Path, **changes):
    arguments = {"diagram_type": "graphviz", "output_format": "svg", "source": SOURCE}
    arguments.update(changes)
    server = arguments.pop("server", kroki.url)
    return render(**arguments, server=server, cache_dir=cache_dir, timeout=5)


@pytest.mark.parametrize("output_format", ["svg", "png", "pdf", "jpeg"])
def test_a_miss_makes_one_request_and_caches_the_file(kroki, tmp_path, output_format):
    path = run(kroki, tmp_path / "cache", output_format=output_format)

    assert path.parent == tmp_path / "cache"
    assert re.fullmatch(rf"{KEY}\.{output_format}", path.name)
    assert path.read_bytes() == FILES[output_format][1] + f"/graphviz/{output_format}".encode()
    [request] = kroki.requests
    assert request.path == f"/graphviz/{output_format}"
    assert request.body == SOURCE.encode()
    assert request.headers["Content-Type"] == "text/plain; charset=utf-8"
    assert request.headers["User-Agent"] == f"sphinxext-kroki/{__version__}"


def test_a_hit_makes_no_request(kroki, tmp_path):
    first = run(kroki, tmp_path)
    second = run(kroki, tmp_path)

    assert first == second
    assert len(kroki.requests) == 1


def test_a_trailing_slash_on_the_server_keeps_the_key(kroki, tmp_path):
    assert run(kroki, tmp_path) == run(kroki, tmp_path, server=kroki.url + "/")


def test_each_part_of_the_request_changes_the_key(kroki, tmp_path):
    paths = [
        run(kroki, tmp_path),
        run(kroki, tmp_path, server=kroki.url + "/kroki"),
        run(kroki, tmp_path, diagram_type="dot"),
        run(kroki, tmp_path, output_format="png"),
        run(kroki, tmp_path, source="digraph { b -> a }"),
    ]

    # Compare the stems, because the extension alone would keep two paths apart even if the format
    # were left out of the key.
    assert len({path.stem for path in paths}) == 5
    assert kroki.requests[1].path == "/kroki/graphviz/svg"


MERMAID_ERROR = (
    b"Error 400: SyntaxError: Parse error on line 2:\n"
    b"graph TD; A-->\n"
    b"--------------^\n"
    b"Expecting 'EOF'\n"
    b"    at Worker._convert (file:///usr/local/kroki/src/worker.js:91:15)\n"
)

FAILURES = [
    (
        "syntax error",
        Answer(400, "text/plain", MERMAID_ERROR),
        "HTTP 400:\nSyntaxError: Parse error on line 2:\ngraph TD; A-->\n--------------^\nExpecting 'EOF'",
    ),
    ("not found", Answer(404, "text/plain", b"Error 404: Not Found"), "HTTP 404:\nNot Found"),
    (
        "redirect",
        Answer(301, "text/html", b"", headers={"Location": "https://kroki.example/graphviz/svg"}),
        "HTTP 301: redirected to https://kroki.example/graphviz/svg; redirects are not followed",
    ),
    (
        "wrong content type",
        Answer(200, "text/html; charset=utf-8", b"<html>portal</html>"),
        "the answer has content type text/html, not image/svg+xml",
    ),
    ("not 200", Answer(203, "image/svg+xml", b"<svg/>"), "HTTP 203, not 200"),
    ("empty body", Answer(200, "image/svg+xml", b""), "the answer is empty"),
    ("cut-off body", Answer(200, "image/svg+xml", b"<svg", content_length=100), "IncompleteRead"),
]


@pytest.mark.parametrize(
    ("answer", "expected"), [(a, e) for _, a, e in FAILURES], ids=[i for i, _, _ in FAILURES]
)
def test_an_unusable_answer_is_an_error_and_caches_nothing(kroki, tmp_path, answer, expected):
    kroki.answer("/graphviz/svg", answer)
    cache_dir = tmp_path / "cache"

    with pytest.raises(RenderError) as caught:
        run(kroki, cache_dir)

    message = str(caught.value)
    assert expected in message
    assert "    at " not in message  # No message carries Mermaid's stack trace.
    assert not cache_dir.exists() or not list(cache_dir.iterdir())


def test_a_long_error_text_is_cut_to_2000_characters(kroki, tmp_path):
    kroki.answer("/graphviz/svg", Answer(400, "text/plain", b"Error 400: " + b"x" * 5000))

    with pytest.raises(RenderError) as caught:
        run(kroki, tmp_path)

    assert str(caught.value) == "HTTP 400:\n" + "x" * 2000


def test_control_characters_in_an_error_text_become_replacement_characters(kroki, tmp_path):
    body = b"Error 400: bad \x1b[31mred\x1b[0m\rspoofed\n\tindented\n"
    kroki.answer("/graphviz/svg", Answer(400, "text/plain", body))

    with pytest.raises(RenderError) as caught:
        run(kroki, tmp_path)

    expected = "HTTP 400:\nbad �[31mred�[0m�spoofed\n\tindented"
    assert str(caught.value) == expected


SERVER_TEXT = [
    (
        "location",
        Answer(301, "text/html", b"", headers={"Location": "https://kroki.example/\x1b[31mx"}),
        "redirected to https://kroki.example/�[31mx;",
    ),
    (
        "content type",
        Answer(200, "image/sv\x1bg+xml", b"<svg/>"),
        "content type image/sv�g+xml, not",
    ),
]


@pytest.mark.parametrize(
    ("answer", "expected"), [(a, e) for _, a, e in SERVER_TEXT], ids=[i for i, _, _ in SERVER_TEXT]
)
def test_server_text_outside_the_error_body_is_made_printable(kroki, tmp_path, answer, expected):
    kroki.answer("/graphviz/svg", answer)

    with pytest.raises(RenderError) as caught:
        run(kroki, tmp_path)

    assert expected in str(caught.value)
    assert "\x1b" not in str(caught.value)


def test_a_raw_status_line_is_made_printable(tmp_path):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(5)
        port = listener.getsockname()[1]

        def answer_with_garbage():
            connection, _ = listener.accept()
            with connection:
                connection.recv(65536)
                connection.sendall(b"HTTP/1.1 \x1b[31mred\r\n\r\n")

        thread = threading.Thread(target=answer_with_garbage)
        thread.start()
        with pytest.raises(RenderError) as caught:
            render(
                "graphviz",
                "svg",
                SOURCE,
                server=f"http://127.0.0.1:{port}",
                cache_dir=tmp_path,
                timeout=5,
            )
        thread.join()

    assert str(caught.value).endswith("�[31mred")


def test_crlf_line_ends_in_an_error_text_stay_line_breaks(kroki, tmp_path):
    kroki.answer("/graphviz/svg", Answer(502, "text/plain", b"Error 502: one\r\ntwo\r\n"))

    with pytest.raises(RenderError) as caught:
        run(kroki, tmp_path)

    assert str(caught.value) == "HTTP 502:\none\ntwo"


MALFORMED_REQUESTS = [
    ("server without a scheme", lambda url: {"server": "kroki.io"}),
    ("non-ASCII server path", lambda url: {"server": url + "/ü"}),
    ("non-ASCII diagram type", lambda url: {"diagram_type": "grüph"}),
    ("lone surrogate in the source", lambda url: {"source": "digraph { \ud800 }"}),
]


@pytest.mark.parametrize(
    "changes", [c for _, c in MALFORMED_REQUESTS], ids=[i for i, _ in MALFORMED_REQUESTS]
)
def test_a_malformed_request_is_an_error_and_caches_nothing(kroki, tmp_path, changes):
    with pytest.raises(RenderError):
        run(kroki, tmp_path / "cache", **changes(kroki.url))

    assert not (tmp_path / "cache").exists() or not list((tmp_path / "cache").iterdir())


@pytest.mark.parametrize(
    ("umask", "mode"), [(0o022, 0o644), (0o077, 0o600)], ids=["umask-022", "umask-077"]
)
def test_a_cache_file_has_the_mode_the_umask_gives(kroki, tmp_path, umask, mode):
    previous = os.umask(umask)
    try:
        path = run(kroki, tmp_path / "cache")
    finally:
        os.umask(previous)

    assert stat.S_IMODE(path.stat().st_mode) == mode


def test_a_slow_answer_times_out(kroki, tmp_path):
    kroki.answer("/graphviz/svg", Answer(200, "image/svg+xml", b"<svg/>", delay=3.0))

    with pytest.raises(RenderError, match="timed out"):
        render("graphviz", "svg", SOURCE, server=kroki.url, cache_dir=tmp_path, timeout=0.5)


def test_a_refused_connection_is_an_error(tmp_path):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    with pytest.raises(RenderError, match="no usable answer from"):
        render(
            "graphviz",
            "svg",
            SOURCE,
            server=f"http://127.0.0.1:{port}",
            cache_dir=tmp_path,
            timeout=5,
        )


def test_a_cache_directory_that_cannot_be_created_is_an_error(kroki, tmp_path):
    blocker = tmp_path / "a-file"
    blocker.write_text("not a directory")

    with pytest.raises(CacheWriteError, match="cannot write the cache file"):
        run(kroki, blocker / "cache")


def test_a_failed_rename_is_an_error_and_leaves_no_temporary_file(kroki, tmp_path):
    cache_dir = tmp_path / "cache"
    target = run(kroki, cache_dir)
    target.unlink()
    target.mkdir()  # A directory under the target's name makes os.replace() fail after the write.

    with pytest.raises(CacheWriteError, match="cannot write the cache file"):
        run(kroki, cache_dir)

    assert [path.name for path in cache_dir.iterdir()] == [target.name]


def test_an_unknown_output_format_is_a_value_error(kroki, tmp_path):
    with pytest.raises(ValueError, match="unknown output format 'txt'"):
        run(kroki, tmp_path, output_format="txt")

    assert kroki.requests == []
