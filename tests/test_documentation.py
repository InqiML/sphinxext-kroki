"""The README's examples build and run, its images belong to their sources, and its claims hold."""

from __future__ import annotations

import ast
import hashlib
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from conftest import KEY, PICTURE, REST_CONF, write_project
from sphinx.errors import ConfigError
from sphinx.testing.util import SphinxTestApp

from sphinxext.kroki.errors import DiagramError

# The package has no public API beyond render(). The README's tables are checked against the code's
# own format table, selection function and timeout.
from sphinxext.kroki.formats import KROKI_FORMATS, primary_format
from sphinxext.kroki.images import TIMEOUT

ROOT = Path(__file__).parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
PROSE = " ".join(README.split())
"""This is the README with each run of whitespace made one space.

That way a sentence matches even where the README breaks it across lines.
"""
REPOSITORY = "https://github.com/InqiML/sphinxext-kroki/blob/main/"
RAW = "https://raw.githubusercontent.com/InqiML/sphinxext-kroki/main/"
"""PyPI shows the README too, so it links to the repository's files by these absolute prefixes."""
FORMATS = ("svg", "png", "pdf", "jpeg")


def code_blocks(info: str) -> list[str]:
    """Return the body of each of the README's code blocks whose info string is ``info``."""
    return re.findall(rf"^```{re.escape(info)}\n(.*?)^```$", README, re.M | re.S)


PYTHON = code_blocks("python")
CONF = 'project = "readme"\n' + "".join(b for b in PYTHON if not b.startswith("from "))
"""This conf.py holds every line that the README tells a user to put there."""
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


MYST_DIAGRAM = re.compile(
    r"^```\{kroki\} (?P<type>[a-z0-9]+)\n(?::[^\n]*\n)*\n(?P<source>(?:(?!```)[^\n]*\n)*)```$",
    re.M,
)
IMAGE = re.compile(rf"^!\[[^\]]*\]\({re.escape(RAW)}(?P<image>[^)]+)\)$", re.M)


def shown_diagrams() -> list[tuple[str, str, str]]:
    """Return the diagram type, the diagram source and the image's path for each README image.

    An image shows the last MyST example above it.
    """
    diagrams = list(MYST_DIAGRAM.finditer(README))
    shown = []
    for image in IMAGE.finditer(README):
        diagram = [d for d in diagrams if d.end() < image.start()][-1]
        shown.append((diagram["type"], diagram["source"].removesuffix("\n"), image["image"]))
    return shown


def test_each_readme_image_is_named_for_its_source():
    shown = shown_diagrams()
    sources = [source for _, source, _ in shown]

    assert shown
    assert len(set(sources)) == len(sources)
    for _, source, image in shown:
        digest = hashlib.sha256(source.encode("utf-8")).hexdigest()[:12]
        assert re.fullmatch(rf"images/[a-z-]+-{digest}\.(png|svg)", image), (image, digest)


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
    """Yield a Sphinx app with the README's conf.py lines.

    The app has loaded the extension and built nothing.
    """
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
    sentence = r"Each connection attempt and each read waits at most (\d+) seconds\."

    assert re.findall(sentence, PROSE) == [f"{TIMEOUT:g}"]


def test_the_readme_offline_example_fills_its_cache_directory(build, kroki, tmp_path):
    [directory] = re.findall(r'^kroki_cache_dir = "([^"]+)"$', CONF, re.M)
    page = ".. kroki:: mermaid\n   :alt: A flow.\n\n   graph TD; A-->B\n"
    srcdir = write_project(tmp_path / "src", CONF, {"index.rst": page})

    build(srcdir)

    # The README's conf.py lines also give Mermaid a PNG fallback.
    cached = sorted(p.suffix for p in (srcdir / directory).iterdir())
    assert cached == [".png", ".svg"]


@pytest.mark.parametrize("flag", ["-b", "-M"])
def test_the_readme_names_where_sphinx_build_keeps_the_cache(kroki, tmp_path, flag):
    # The README says "With `-b`, it is `<output directory>/.doctrees/kroki`", and this finds the
    # part of the path below the placeholder.
    [below] = re.findall(rf"With `(?:sphinx-build )?{flag}`.*?`<[a-z ]+>(/[^`]+)`", PROSE)
    page = ".. kroki:: mermaid\n   :alt: A flow.\n\n   graph TD; A-->B\n"
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": page})
    out = tmp_path / "out"

    command = [sys.executable, "-m", "sphinx", flag, "html", str(srcdir), str(out), "-q"]
    result = subprocess.run(
        [*command, "-D", f"kroki_url={kroki.url}"], capture_output=True, text=True
    )

    assert result.returncode == 0, result.stderr
    assert [path.suffix for path in Path(f"{out}{below}").iterdir()] == [".svg"]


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


def test_the_readme_format_table_matches_the_code():
    [version] = re.findall(r"Kroki (v\d+\.\d+\.\d+) offers these formats", PROSE)
    header, rows = readme_table("Diagram types")
    assert [name.lower() for name in header[1:]] == list(FORMATS)
    documented = {}
    for types, *marks in rows:
        offered = tuple(name for name, mark in zip(FORMATS, marks, strict=True) if mark == "yes")
        for diagram_type in re.findall(r"`([a-z0-9]+)`", types):
            documented[diagram_type] = offered

    expected = {
        name: tuple(f for f in FORMATS if f in formats) for name, formats in KROKI_FORMATS.items()
    }
    assert documented == expected
    # formats.py names the Kroki release that its table was read from.
    formats_module = ROOT / "src" / "sphinxext" / "kroki" / "formats.py"
    assert f"Kroki {version}'s output formats" in formats_module.read_text(encoding="utf-8")


# Graphviz offers every format, so only the README's list decides whether its fallback is allowed.
# Excalidraw offers only SVG.
FALLBACKS = [("graphviz", output_format) for output_format in FORMATS] + [("excalidraw", "png")]


@pytest.mark.parametrize(
    ("diagram_type", "fallback"), FALLBACKS, ids=[f"{t}-{f}" for t, f in FALLBACKS]
)
def test_the_readme_fallback_rule_matches_the_code(build, tmp_path, diagram_type, fallback):
    [rule] = re.findall(
        r"A fallback must be (.+?), and Kroki must offer it for the diagram type\.", PROSE
    )
    allowed = re.findall(r"`([a-z]+)`", rule)
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": "Empty\n=====\n"})
    setting = {"kroki_html_fallback_formats": {diagram_type: fallback}}

    if fallback in allowed and fallback in KROKI_FORMATS[diagram_type]:
        build(srcdir, **setting)
    else:
        with pytest.raises(ConfigError):
            build(srcdir, **setting)


def test_the_readme_requirements_match_pyproject():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    [python] = re.findall(r"^- Python (\S+) or later$", README, re.M)
    assert project["project"]["requires-python"] == f">={python}"
    [(lowest, below)] = re.findall(r"^- Sphinx (\S+) or later, below (\S+)$", README, re.M)
    assert project["project"]["dependencies"] == [f"sphinx>={lowest},<{below}"]
    [myst] = re.findall(r"^- myst-parser for MyST pages; the tests use (\S+)$", README, re.M)
    assert f"myst-parser=={myst}" in project["dependency-groups"]["dev"]
