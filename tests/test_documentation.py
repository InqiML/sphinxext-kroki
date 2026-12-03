"""The README's examples build and run, its images follow their sources, and its tables match the code."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from conftest import KEY, PICTURE, REST_CONF, write_project
from sphinx.testing.util import SphinxTestApp

from sphinxext.kroki.errors import DiagramError

# The package has no public API beyond render(). The README's tables are checked against the code's
# own format table, selection function and timeout.
from sphinxext.kroki.formats import KROKI_FORMATS, primary_format
from sphinxext.kroki.images import TIMEOUT

ROOT = Path(__file__).parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
REPOSITORY = "https://github.com/InqiML/sphinxext-kroki/blob/main/"
RAW = "https://raw.githubusercontent.com/InqiML/sphinxext-kroki/main/"
"""PyPI shows the README too, so it links to the repository's files by these absolute prefixes."""


def code_blocks(info: str) -> list[str]:
    """Return the body of each of the README's code blocks whose info string is ``info``."""
    return re.findall(rf"^```{re.escape(info)}\n(.*?)^```$", README, re.M | re.S)


PYTHON = code_blocks("python")
CONF = 'project = "readme"\n' + "".join(b for b in PYTHON if not b.startswith("from "))
"""A conf.py of every line that the README tells a user to put there."""
[RENDER_EXAMPLE] = [b for b in PYTHON if b.startswith("from ")]

# The MyST examples sit inside four-backtick blocks, so that the README shows their fences.
MYST_DIAGRAMS = re.findall(r"^```\{kroki\}.*?^```$", README, re.M | re.S)
REST_DIAGRAMS = code_blocks("rst")
EXAMPLES = {
    "myst": ("index.md", "# README\n\n", MYST_DIAGRAMS),
    "rest": ("index.rst", "README\n======\n\n", REST_DIAGRAMS),
}


@pytest.mark.parametrize(("page_name", "title", "diagrams"), EXAMPLES.values(), ids=EXAMPLES.keys())
def test_the_readme_examples_build(build, tmp_path, page_name, title, diagrams):
    assert diagrams
    page = title + "\n\n".join(diagrams) + "\n"
    app = build(write_project(tmp_path / "src", CONF, {page_name: page}))

    html = (app.outdir / "index.html").read_text(encoding="utf-8")
    assert len(re.findall(rf'src="_images/{KEY}\.\w+"', html)) == len(diagrams)
    # The README's conf.py lines give Mermaid a PNG fallback, so each Mermaid diagram is a <picture>.
    mermaid = [d for d in diagrams if re.match(r"(```\{kroki\}|\.\. kroki::) mermaid\n", d)]
    assert len(PICTURE.findall(html)) == len(mermaid)


def test_the_readme_render_example_runs(kroki, tmp_path, monkeypatch, capsys):
    # The example names kroki.io. Here it calls the fake server, and its cache lands in tmp_path.
    assert RENDER_EXAMPLE.count('"https://kroki.io"') == 1
    monkeypatch.chdir(tmp_path)

    exec(RENDER_EXAMPLE.replace('"https://kroki.io"', repr(kroki.url)), {})

    [printed] = capsys.readouterr().out.splitlines()
    assert (tmp_path / printed).is_file()
    assert [r.path for r in kroki.requests] == ["/mermaid/svg"]


SHOWN = re.compile(
    r"^````markdown\n```\{kroki\} (?P<type>[a-z0-9]+)\n(?::[^\n]*\n)*\n"
    r"(?P<source>(?:(?!```)[^\n]*\n)*)```\n````\n\n"
    rf"!\[[^\]]*\]\({re.escape(RAW)}(?P<image>[^)]+)\)",
    re.M,
)


def shown_diagrams() -> list[tuple[str, str, str]]:
    """Return the diagram type, the diagram source and the image's path for each README image.

    Each image follows the MyST example that holds its source.
    """
    return [
        (match["type"], match["source"].removesuffix("\n"), match["image"])
        for match in SHOWN.finditer(README)
    ]


def test_each_readme_image_follows_its_source():
    images = re.findall(rf"!\[[^\]]*\]\({re.escape(RAW)}([^)]+)\)", README)

    assert images
    assert [image for _, _, image in shown_diagrams()] == images


def test_the_readme_links_to_files_that_exist():
    links = re.findall(r"\]\(([^)]+)\)", README)

    # A relative link would break on PyPI.
    assert [link for link in links if not urlsplit(link).scheme] == []
    paths = [
        link.removeprefix(prefix)
        for link in links
        for prefix in (REPOSITORY, RAW)
        if link.startswith(prefix)
    ]
    assert "LICENSE" in paths
    assert [path for path in paths if not (ROOT / path).is_file()] == []


def readme_table(first_header: str) -> tuple[list[str], list[list[str]]]:
    """Return the header and body rows of the README table whose header starts with first_header."""
    lines = README.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(f"| {first_header} |"))
    table = []
    for line in [lines[start], *lines[start + 2 :]]:
        if not line.startswith("|"):
            break
        table.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return table[0], table[1:]


@pytest.fixture
def unbuilt_app(tmp_path):
    """A Sphinx app with the README's conf.py lines. It has loaded the extension and built nothing."""
    srcdir = write_project(tmp_path / "src", CONF, {"index.rst": "Empty\n=====\n"})
    app = SphinxTestApp("html", srcdir=srcdir)
    yield app
    app.cleanup()


def test_the_readme_settings_match_the_code(unbuilt_app):
    header, rows = readme_table("Setting")
    assert header == ["Setting", "Default", "Meaning"]
    documented = {name.strip("`"): default.strip("`") for name, default, _ in rows}

    values = unbuilt_app.config.values
    assert set(documented) == {name for name in values if name.startswith("kroki_")}
    for name, default in documented.items():
        assert values[name].default == ast.literal_eval(default)


def test_the_readme_timeout_matches_the_code():
    assert re.findall(r"(\d+)\s+seconds", README) == [f"{TIMEOUT:g}"]


def test_the_readme_options_match_the_directive(build, tmp_path):
    page = ".. kroki:: mermaid\n   :alt: A flow.\n   :wdth: 50%\n\n   graph TD; A-->B\n"
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": page})

    with pytest.raises(DiagramError) as caught:
        build(srcdir)

    # The message for an unknown option lists every option the directive has.
    [listed] = re.findall(r"Options: (.+)\.$", str(caught.value))
    header, rows = readme_table("Option")
    assert header == ["Option", "Value", "Effect"]
    assert sorted(option.strip("`") for option, *_ in rows) == listed.split(", ")


def test_the_readme_builder_table_matches_sphinx(unbuilt_app):
    header, rows = readme_table("Builder")
    diagram_types = [name.lower() for name in header[1:]]
    assert diagram_types == ["mermaid", "plantuml", "excalidraw"]
    builders = unbuilt_app.registry.builders
    for names, *cells in rows:
        listed = re.findall(r"`([a-z]+)`", names)
        assert listed
        for name in listed:
            accepted = list(builders[name].supported_image_types)
            for diagram_type, cell in zip(diagram_types, cells, strict=True):
                if not accepted:
                    expected = "source"
                else:
                    chosen = primary_format(diagram_type, accepted)
                    expected = chosen.upper() if chosen else "error"
                assert cell == expected, (name, diagram_type)


def test_the_readme_names_every_svg_only_type():
    [listing] = re.findall(r"only as SVG: (.+?)\.", README, re.S)
    svg_only = sorted(name for name, formats in KROKI_FORMATS.items() if formats == ("svg",))

    assert re.findall(r"`([a-z0-9]+)`", listing) == svg_only
