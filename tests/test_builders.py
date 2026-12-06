"""These tests build whole Sphinx projects.

They check that each builder gets a format it accepts, and they cover the options, failures,
references, rebuilds and settings.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

import pytest
from conftest import FENCE, KEY, MYST_CONF, REST_CONF, Answer, write_project
from sphinx.errors import ConfigError

from sphinxext.kroki.errors import DiagramError

TWO_DIAGRAMS = """\
    .. kroki:: mermaid
       :alt: A Mermaid flow.

       graph TD; A-->B

    .. kroki:: plantuml
       :caption: A PlantUML sequence.

       @startuml
       A -> B
       @enduml
    """


def html_images(html: str) -> list[tuple[str, str]]:
    return re.findall(rf'src="_images/({KEY})\.(\w+)"', html)


@pytest.mark.parametrize(
    ("builder", "page"), [("html", "index.html"), ("singlehtml", "index.html")]
)
def test_html_builders_get_svg(build, kroki, tmp_path, builder, page):
    app = build(write_project(tmp_path / "src", REST_CONF, {"index.rst": TWO_DIAGRAMS}), builder)

    images = html_images((app.outdir / page).read_text(encoding="utf-8"))
    assert [extension for _, extension in images] == ["svg", "svg"]
    for key, extension in images:
        assert (app.outdir / "_images" / f"{key}.{extension}").is_file()
    assert sorted(r.path for r in kroki.requests) == ["/mermaid/svg", "/plantuml/svg"]


def test_latex_gets_pdf_where_kroki_has_it_and_png_otherwise(build, kroki, tmp_path):
    app = build(write_project(tmp_path / "src", REST_CONF, {"index.rst": TWO_DIAGRAMS}), "latex")

    tex = next(app.outdir.glob("*.tex")).read_text(encoding="utf-8")
    included = re.findall(rf"\{{\{{({KEY})\}}\.(png|pdf)\}}", tex)
    assert [extension for _, extension in included] == ["png", "pdf"]
    for key, extension in included:
        assert (app.outdir / f"{key}.{extension}").is_file()
    assert sorted(r.path for r in kroki.requests) == ["/mermaid/png", "/plantuml/pdf"]


def test_latex_cannot_take_an_svg_only_type(build, tmp_path):
    page = ".. kroki:: excalidraw\n   :alt: A sketch.\n\n   {}\n"
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": page})

    with pytest.raises(DiagramError) as caught:
        build(srcdir, "latex")

    assert str(caught.value) == (
        "index.rst:1: The latex builder accepts application/pdf, image/png, image/jpeg, "
        "and Kroki renders excalidraw only as svg."
    )


def test_a_no_image_builder_gets_the_source_and_calls_no_kroki(build, kroki, tmp_path):
    app = build(write_project(tmp_path / "src", REST_CONF, {"index.rst": TWO_DIAGRAMS}), "text")

    text = (app.outdir / "index.txt").read_text(encoding="utf-8")
    assert "graph TD; A-->B" in text
    assert "@startuml" in text
    assert "A PlantUML sequence." in text
    assert kroki.requests == []


def test_each_image_option_reaches_the_output(build, tmp_path):
    page = """\
        .. kroki:: graphviz
           :alt: A small graph.
           :width: 50%
           :height: 40px
           :align: center
           :class: wide

           digraph { a -> b }
        """
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": page})

    html = (build(srcdir).outdir / "index.html").read_text(encoding="utf-8")
    [tag] = re.findall(r"<img [^>]*>", html)
    assert 'alt="A small graph."' in tag
    assert re.search(r'class="[^"]*\balign-center\b', tag)
    assert re.search(r'class="[^"]*\bwide\b', tag)
    assert re.search(r"width:\s*50(\.0)?%", tag)
    assert re.search(r"height:\s*40(\.0)?px", tag)
    tex = next(build(srcdir, "latex").outdir.glob("*.tex")).read_text(encoding="utf-8")
    # Sphinx 9.2's LaTeX writer centres a block image with \hspace*{\fill} on both sides.
    assert re.search(
        rf"\{{\\hspace\*\{{\\fill\}}\\sphinxincludegraphics\[[^\]]*width=[^\]]*height=[^\]]*\]"
        rf"\{{\{{{KEY}\}}\.pdf\}}\\hspace\*\{{\\fill\}}\}}",
        tex,
    )


def test_align_goes_to_the_figure_when_there_is_a_caption(build, tmp_path):
    page = ".. kroki:: graphviz\n   :caption: A small graph.\n   :align: right\n\n   digraph { a -> b }\n"
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": page})

    html = (build(srcdir).outdir / "index.html").read_text(encoding="utf-8")
    assert re.search(r'<figure class="[^"]*\balign-right\b', html)
    assert "align-right" not in re.findall(r"<img [^>]*>", html)[0]
    tex = next(build(srcdir, "latex").outdir.glob("*.tex")).read_text(encoding="utf-8")
    assert r"\begin{wrapfigure}{r}" in tex


CAPTIONED = {
    "rest": (
        REST_CONF,
        "index.rst",
        ".. kroki:: mermaid\n   :caption: The six *steps*, in order.\n\n   graph TD; A-->B\n",
    ),
    "myst": (
        MYST_CONF,
        "index.md",
        f"{FENCE}{{kroki}} mermaid\n:caption: The six *steps*, in order.\n\ngraph TD; A-->B\n{FENCE}\n",
    ),
}


@pytest.mark.parametrize(("conf", "page_name", "page"), CAPTIONED.values(), ids=CAPTIONED.keys())
def test_the_alt_text_falls_back_to_the_caption(build, tmp_path, conf, page_name, page):
    app = build(write_project(tmp_path / "src", conf, {page_name: page}))

    html = (app.outdir / "index.html").read_text(encoding="utf-8")
    assert 'alt="The six steps, in order."' in html
    assert "<em>steps</em>" in html


def test_a_render_failure_names_the_page_server_type_and_format(build, kroki, tmp_path):
    kroki.answer(
        "/mermaid/svg",
        Answer(400, "text/plain", b"Error 400: SyntaxError: Parse error on line 2:\n--^"),
    )
    page = ".. kroki:: mermaid\n   :alt: A flow.\n\n   graph TD; A-->\n"
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": page})

    with pytest.raises(DiagramError) as caught:
        build(srcdir)

    assert str(caught.value) == (
        f"index.rst:1: Kroki at {kroki.url} could not render the mermaid diagram as svg: HTTP 400:\n"
        "SyntaxError: Parse error on line 2:\n--^"
    )


INDEX = "Index\n=====\n\n.. toctree::\n\n   second\n"
EXIT_CASES = {
    "usage error": (
        [],
        {"index.rst": ".. kroki:: mermiad\n   :alt: A.\n\n   x\n"},
        'index.rst:1: Unknown diagram type "mermiad".',
        ['index.rst:1: ERROR: Unknown diagram type "mermiad".'],
    ),
    "usage error under -W": (
        ["-W"],
        {"index.rst": ".. kroki:: mermiad\n   :alt: A.\n\n   x\n"},
        'index.rst:1: Unknown diagram type "mermiad".',
        ['index.rst:1: ERROR: Unknown diagram type "mermiad".'],
    ),
    "render failure": (
        [],
        {"index.rst": ".. kroki:: mermaid\n   :alt: A.\n\n   x\n"},
        "index.rst:1: Kroki at ",
        ["index.rst:1: ERROR: Kroki at "],
    ),
    # docutils logs the cause itself, so the error is built with log=False. That leaves one ERROR
    # line, not two.
    "options block in a serial read": (
        [],
        {
            "index.rst": INDEX,
            "second.rst": "Second\n======\n\n.. kroki:: mermaid\n   :alt: A.\n   x\n",
        },
        "second.rst:4: The kroki directive's options cannot be parsed: invalid option block.",
        ['second.rst:4: ERROR: Error in "kroki" directive:'],
    ),
    # Under -j 2, Sphinx 9.2 drops a failed chunk's log records before it replays them, in
    # sphinx/util/parallel.py. So no ERROR line reaches stderr, but the exception's first line does.
    "options block in a parallel read": (
        ["-j", "2"],
        {
            "index.rst": INDEX,
            "second.rst": "Second\n======\n\n.. kroki:: mermaid\n   :alt: A.\n   x\n",
        },
        "second.rst:4: The kroki directive's options cannot be parsed: invalid option block.",
        [],
    ),
}


@pytest.mark.parametrize(
    ("flags", "pages", "message", "error_lines"), EXIT_CASES.values(), ids=EXIT_CASES.keys()
)
def test_sphinx_build_exits_with_status_2_with_or_without_w(
    kroki, tmp_path, flags, pages, message, error_lines
):
    kroki.answer("/mermaid/svg", Answer(500, "text/plain", b"Error 500: boom"))
    srcdir = write_project(tmp_path / "src", REST_CONF, pages)

    command = [
        sys.executable,
        "-m",
        "sphinx",
        "-q",
        *flags,
        "-b",
        "html",
        "-D",
        f"kroki_url={kroki.url}",
    ]
    result = subprocess.run(
        [*command, str(srcdir), str(tmp_path / "out")], capture_output=True, text=True
    )

    assert result.returncode == 2
    assert message in result.stderr
    logged = [line for line in result.stderr.splitlines() if "ERROR:" in line]
    assert len(logged) == len(error_lines)
    for line, expected in zip(logged, error_lines, strict=True):
        assert expected in line
    assert ("Sphinx parallel build error!" in result.stderr) == ("-j" in flags)


def test_a_second_build_reuses_the_cache(build, kroki, tmp_path):
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": TWO_DIAGRAMS})

    build(srcdir, "html")
    build(srcdir, "singlehtml")

    assert sorted(r.path for r in kroki.requests) == ["/mermaid/svg", "/plantuml/svg"]


ONE_DIAGRAM = ".. kroki:: mermaid\n   :alt: A flow.\n\n   graph TD; A-->B\n"


def test_a_committed_cache_directory_builds_offline(build, kroki, tmp_path):
    conf = REST_CONF + 'kroki_cache_dir = "diagrams"\n'
    srcdir = write_project(tmp_path / "src", conf, {"index.rst": TWO_DIAGRAMS})
    first = build(srcdir)
    assert len(kroki.requests) == 2
    first_html = (first.outdir / "index.html").read_text(encoding="utf-8")
    # This copy stands for a fresh checkout. It has the sources and the cache directory, but no
    # doctrees.
    checkout = tmp_path / "checkout"
    shutil.copytree(srcdir, checkout, ignore=shutil.ignore_patterns("_build"))
    kroki.requests.clear()

    second = build(checkout)

    assert kroki.requests == []
    assert (second.outdir / "index.html").read_text(encoding="utf-8") == first_html
    images = {p.name for p in (first.outdir / "_images").iterdir()}
    assert images
    assert {p.name for p in (second.outdir / "_images").iterdir()} == images


# conf.py is in project/ and the pages are in project/src/, so the configuration directory is not
# the source directory. Each row gives a value for conf.py, and the place below tmp_path where the
# cache should land.
CACHE_DIRECTORIES = {
    "relative": ('"diagrams"', "project/diagrams"),
    "relative Path": ('Path("diagrams")', "project/diagrams"),
    "absolute": ('"{tmp_path}/absolute"', "absolute"),
}


@pytest.mark.parametrize(
    ("value", "cache"), CACHE_DIRECTORIES.values(), ids=CACHE_DIRECTORIES.keys()
)
def test_the_cache_directory_starts_at_the_configuration_directory(kroki, tmp_path, value, cache):
    setting = value.format(tmp_path=tmp_path)
    conf = f"from pathlib import Path\n{REST_CONF}kroki_cache_dir = {setting}\n"
    project = write_project(tmp_path / "project", conf, {"src/index.rst": ONE_DIAGRAM})

    # -W turns any warning into a failure, such as Sphinx's warning about the setting's type.
    command = [sys.executable, "-m", "sphinx", "-q", "-W", "-b", "html", "-c", str(project)]
    result = subprocess.run(
        [*command, "-D", f"kroki_url={kroki.url}", str(project / "src"), str(tmp_path / "out")],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert [path.suffix for path in (tmp_path / cache).iterdir()] == [".svg"]


def test_a_cache_failure_is_reported_as_a_local_one(build, tmp_path):
    page = ".. kroki:: mermaid\n   :alt: A flow.\n\n   graph TD; A-->B\n"
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": page})
    blocker = srcdir / "_build" / "doctrees" / "kroki"
    blocker.parent.mkdir(parents=True)
    blocker.write_text("not a directory")

    with pytest.raises(DiagramError) as caught:
        build(srcdir)

    message = str(caught.value)
    assert message.startswith("index.rst:1: Cannot render the mermaid diagram as svg: ")
    assert f"cannot write the cache file {blocker}" in message
    assert "Kroki at" not in message


def test_a_changed_diagram_file_renders_again(build, kroki, tmp_path):
    page = ".. kroki:: mermaid\n   :alt: A flow.\n   :file: flow.mmd\n"
    srcdir = write_project(
        tmp_path / "src", REST_CONF, {"index.rst": page, "flow.mmd": "graph TD; A-->B\n"}
    )
    first = html_images((build(srcdir).outdir / "index.html").read_text(encoding="utf-8"))

    diagram_file = srcdir / "flow.mmd"
    diagram_file.write_text("graph TD; B-->A\n", encoding="utf-8")
    later = diagram_file.stat().st_mtime_ns + 2_000_000_000
    os.utime(diagram_file, ns=(later, later))
    app = build(srcdir)
    second = html_images((app.outdir / "index.html").read_text(encoding="utf-8"))

    assert first != second
    assert (app.outdir / "_images" / f"{second[0][0]}.svg").is_file()
    assert [r.body for r in kroki.requests] == [b"graph TD; A-->B\n", b"graph TD; B-->A\n"]


def test_a_file_path_with_a_leading_slash_starts_at_the_source_directory(build, kroki, tmp_path):
    pages = {
        "index.rst": "Index\n=====\n\n.. toctree::\n\n   sub/page\n",
        "sub/page.rst": "Page\n====\n\n.. kroki:: mermaid\n   :alt: A flow.\n   :file: /flow.mmd\n",
        "flow.mmd": "graph TD; A-->B\n",
    }
    srcdir = write_project(tmp_path / "src", REST_CONF, pages)

    build(srcdir)

    assert [r.body for r in kroki.requests] == [b"graph TD; A-->B\n"]


REST_REFERENCES = """\
    See :ref:`the flow <flow>` and :numref:`sequence`.

    .. _flow:

    .. kroki:: mermaid
       :alt: A flow.

       graph TD; A-->B

    .. _sequence:

    .. kroki:: plantuml
       :caption: A sequence.

       @startuml
       A -> B
       @enduml
    """

MYST_REFERENCES = f"""\
See {{ref}}`the flow <flow>` and {{numref}}`sequence`.

(flow)=
{FENCE}{{kroki}} mermaid
:alt: A flow.

graph TD; A-->B
{FENCE}

(sequence)=
{FENCE}{{kroki}} plantuml
:caption: A sequence.

@startuml
A -> B
@enduml
{FENCE}
"""


@pytest.mark.parametrize("builder", ["html", "singlehtml"])
@pytest.mark.parametrize(
    ("conf", "page_name", "page"),
    [(REST_CONF, "index.rst", REST_REFERENCES), (MYST_CONF, "index.md", MYST_REFERENCES)],
    ids=["rest", "myst"],
)
def test_labels_before_diagrams_keep_their_anchors(build, tmp_path, builder, conf, page_name, page):
    app = build(write_project(tmp_path / "src", conf, {page_name: page}), builder)

    html = (app.outdir / "index.html").read_text(encoding="utf-8")
    assert re.search(r'<img [^>]*id="flow"', html)
    assert 'href="#flow"' in html
    # Every numbered caption says "Fig. 1", but only a resolved numref links to the figure.
    assert 'href="#sequence"' in html
    assert "std-numref" in html


INVALID = [
    (
        "no scheme",
        {"kroki_url": "kroki.io"},
        "kroki_url must be an http or https address with a host",
    ),
    (
        "ftp",
        {"kroki_url": "ftp://kroki.io"},
        "kroki_url must be an http or https address with a host",
    ),
    (
        "unknown type",
        {"kroki_html_fallback_formats": {"mermiad": "png"}},
        "unknown diagram type, 'mermiad'",
    ),
    ("svg", {"kroki_html_fallback_formats": {"mermaid": "svg"}}, "must be png or jpeg, not 'svg'"),
    ("pdf", {"kroki_html_fallback_formats": {"plantuml": "pdf"}}, "must be png or jpeg, not 'pdf'"),
    (
        "not offered",
        {"kroki_html_fallback_formats": {"excalidraw": "png"}},
        "Kroki renders excalidraw only as svg, not as png",
    ),
]


@pytest.mark.parametrize(
    ("overrides", "expected"), [(o, e) for _, o, e in INVALID], ids=[i for i, _, _ in INVALID]
)
def test_an_invalid_setting_is_refused(build, tmp_path, overrides, expected):
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": "Empty\n=====\n"})

    with pytest.raises(ConfigError, match=re.escape(expected)):
        build(srcdir, **overrides)
