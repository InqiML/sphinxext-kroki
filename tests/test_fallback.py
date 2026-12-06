"""HTML builders write a <picture> for a diagram type that has a fallback format."""

from __future__ import annotations

import subprocess
import sys

import pytest
from conftest import PICTURE, REST_CONF, write_project

FALLBACK_CONF = REST_CONF + 'kroki_html_fallback_formats = {"mermaid": "png"}\n'
FLOW = ".. kroki:: mermaid\n   :alt: A flow.\n   :width: 60%\n\n   graph TD; A-->B\n"
SEQUENCE = ".. kroki:: plantuml\n   :alt: A sequence.\n\n   @startuml\n   A -> B\n   @enduml\n"


@pytest.mark.parametrize("builder", ["html", "singlehtml"])
def test_a_listed_type_gets_a_picture_with_a_png_fallback(build, kroki, tmp_path, builder):
    srcdir = write_project(tmp_path / "src", FALLBACK_CONF, {"index.rst": FLOW + "\n" + SEQUENCE})
    app = build(srcdir, builder)

    html = (app.outdir / "index.html").read_text(encoding="utf-8")
    [(svg, png)] = PICTURE.findall(html)
    assert (app.outdir / "_images" / f"{svg}.svg").is_file()
    assert (app.outdir / "_images" / f"{png}.png").is_file()
    picture = html[html.index("<picture>") : html.index("</picture>")]
    assert "<a " not in picture
    assert html.count("<picture>") == 1
    assert sorted(r.path for r in kroki.requests) == [
        "/mermaid/png",
        "/mermaid/svg",
        "/plantuml/svg",
    ]


def test_a_label_before_a_picture_keeps_its_anchor(build, tmp_path):
    page = "See :ref:`the flow <flow>`.\n\n.. _flow:\n\n" + FLOW
    srcdir = write_project(tmp_path / "src", FALLBACK_CONF, {"index.rst": page})

    html = (build(srcdir).outdir / "index.html").read_text(encoding="utf-8")

    assert len(PICTURE.findall(html)) == 1
    assert '<picture id="flow">' in html
    assert 'href="#flow"' in html


def test_other_builders_ignore_the_fallback(build, kroki, tmp_path):
    srcdir = write_project(tmp_path / "src", FALLBACK_CONF, {"index.rst": FLOW})
    build(srcdir, "latex")

    assert [r.path for r in kroki.requests] == ["/mermaid/png"]


def test_a_parallel_build_writes_the_picture_on_a_later_page(kroki, tmp_path):
    pages = {
        "index.rst": "Index\n=====\n\n.. toctree::\n\n   first\n   second\n",
        "first.rst": "First\n=====\n\nNo diagram.\n",
        "second.rst": "Second\n======\n\n" + FLOW,
    }
    srcdir = write_project(tmp_path / "src", FALLBACK_CONF, pages)
    outdir = tmp_path / "out"

    # Run Sphinx in a subprocess, because forking inside pytest's process while the fake server's
    # thread runs makes Python 3.13 warn.
    command = [sys.executable, "-m", "sphinx", "-q", "-j", "2", "-b", "html"]
    result = subprocess.run(
        [*command, "-D", f"kroki_url={kroki.url}", str(srcdir), str(outdir)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr

    [(svg, png)] = PICTURE.findall((outdir / "second.html").read_text(encoding="utf-8"))
    assert (outdir / "_images" / f"{svg}.svg").is_file()
    assert (outdir / "_images" / f"{png}.png").is_file()
