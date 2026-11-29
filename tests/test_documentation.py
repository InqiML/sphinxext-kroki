"""The documented examples run, the README builds, and the reference pages match the code."""

from __future__ import annotations

import ast
import re
import runpy
import shutil
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from conftest import MYST_CONF, PICTURE, REST_CONF, write_project
from sphinx.testing.util import SphinxTestApp
from test_usage_errors import REST

from sphinxext.kroki.errors import DiagramError

# The API page documents none of the next three names, and the package has no public API yet. The
# reference pages are checked against the code's own format table, selection function and timeout.
from sphinxext.kroki.formats import KROKI_FORMATS, primary_format
from sphinxext.kroki.images import TIMEOUT

ROOT = Path(__file__).parents[1]
DOCS = ROOT / "docs"
README = ROOT / "README.md"
LLMS = DOCS / "llms.txt"
FORMATS_PAGE = DOCS / "diagrams" / "reference" / "kroki-output-formats.md"
OPTIONS_PAGE = DOCS / "diagrams" / "reference" / "directive-options.md"
PIPELINE_PAGE = DOCS / "diagrams" / "design" / "rendering-pipeline.md"
SETTINGS_PAGE = DOCS / "diagrams" / "reference" / "configuration-values.md"
ORDER = ("svg", "png", "pdf", "jpeg")


@pytest.mark.parametrize(("language", "pictures"), [("myst", 1), ("rest", 0)], ids=["myst", "rest"])
def test_a_documented_example_builds(build, tmp_path, language, pictures):
    srcdir = tmp_path / language
    shutil.copytree(DOCS / "examples" / language, srcdir)

    app = build(srcdir)

    # Only the MyST example's conf.py sets the Mermaid fallback.
    assert len(PICTURE.findall((app.outdir / "index.html").read_text(encoding="utf-8"))) == pictures
    assert len(list((app.outdir / "_images").glob("*.svg"))) == 2
    assert len(list((app.outdir / "_images").glob("*.png"))) == pictures


def test_the_render_example_runs(kroki, tmp_path, capsys):
    example = runpy.run_path(str(DOCS / "examples" / "render_example.py"))

    path = example["main"](server=kroki.url, cache_dir=str(tmp_path))

    assert path.is_file()
    assert capsys.readouterr().out.strip() == str(path)


def test_the_readme_examples_build(build, tmp_path):
    blocks = re.findall(r"^```\{kroki\}.*?^```$", README.read_text(encoding="utf-8"), re.M | re.S)
    assert blocks
    srcdir = write_project(
        tmp_path / "src", MYST_CONF, {"index.md": "# README\n\n" + "\n\n".join(blocks) + "\n"}
    )

    build(srcdir)


def test_the_readme_extensions_line_matches_the_example():
    [block] = re.findall(r"^```python\n(.*?)^```$", README.read_text(encoding="utf-8"), re.M | re.S)
    example = (DOCS / "examples" / "myst" / "conf.py").read_text(encoding="utf-8").splitlines()

    assert block.splitlines() == [line for line in example if line.startswith("extensions = ")]


def relative_link_paths(text: str) -> list[str]:
    """Return the path of every Markdown link without a scheme, whatever fragment it carries."""
    parts = [urlsplit(link) for link in re.findall(r"\]\(([^)]+)\)", text)]
    return [part.path for part in parts if not part.scheme and part.path]


def readme_links() -> list[str]:
    return relative_link_paths(README.read_text(encoding="utf-8"))


def test_the_readme_links_resolve():
    relative = readme_links()

    assert "LICENSE" in relative
    assert [path for path in relative if not (ROOT / path).is_file()] == []


def markdown_table(page: Path, first_header: str) -> tuple[list[str], list[list[str]]]:
    """Return the header and body rows of the first table whose header starts with first_header."""
    lines = page.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(f"| {first_header} |"))
    table = []
    for line in [lines[start], *lines[start + 2 :]]:
        if not line.startswith("|"):
            break
        table.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return table[0], table[1:]


@pytest.fixture
def unbuilt_app(tmp_path):
    """A Sphinx app that has loaded the extension and built nothing."""
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": "Empty\n=====\n"})
    app = SphinxTestApp("html", srcdir=srcdir)
    yield app
    app.cleanup()


def test_the_documented_format_table_matches_the_code():
    header, rows = markdown_table(FORMATS_PAGE, "Diagram types")
    assert header[1:] == list(ORDER)
    documented = {}
    for types, *marks in rows:
        formats = tuple(name for name, mark in zip(ORDER, marks, strict=True) if mark == "yes")
        for diagram_type in re.findall(r"`([a-z0-9]+)`", types):
            documented[diagram_type] = formats

    expected = {
        name: tuple(f for f in ORDER if f in formats) for name, formats in KROKI_FORMATS.items()
    }
    assert documented == expected


def test_the_documented_builder_table_matches_sphinx(unbuilt_app):
    header, rows = markdown_table(FORMATS_PAGE, "Builder")
    assert header[:2] == ["Builder", "Accepted image types, in order"]
    diagram_types = header[2:]
    assert diagram_types == ["mermaid", "plantuml", "excalidraw"]
    builders = unbuilt_app.registry.builders
    unknown = set()
    for names, accepted, *columns in rows:
        listed = re.findall(r"`([a-z-]+)`", names)
        types = re.findall(r"`([^`]+)`", accepted)
        known = [builders[name] for name in listed if name in builders]
        unknown |= set(listed) - set(builders)
        assert known
        for builder in known:
            assert list(builder.supported_image_types) == types
        for diagram_type, documented in zip(diagram_types, columns, strict=True):
            if not types:
                assert documented == "literal block"
            else:
                chosen = primary_format(diagram_type, types)
                assert documented == (chosen or "render failure")
    # These two come from the docs group's sphinx-markdown-builder and sphinx-llm, not from Sphinx.
    assert unknown == {"markdown", "llms-markdown"}


def test_the_documented_settings_match_the_code(unbuilt_app):
    header, rows = markdown_table(SETTINGS_PAGE, "Setting")
    assert header == ["Setting", "Default", "Rebuild", "Meaning"]
    assert len(rows) == 2
    for name, default, rebuild, _meaning in rows:
        option = unbuilt_app.config.values[name.strip("`")]
        assert option.default == ast.literal_eval(default.strip("`"))
        assert option.rebuild == rebuild.strip("`")


@pytest.mark.parametrize(
    "page", [PIPELINE_PAGE, SETTINGS_PAGE], ids=["rendering-pipeline", "configuration-values"]
)
def test_the_documented_timeout_matches_the_code(page):
    documented = re.findall(r"(\d+)\s+seconds", page.read_text(encoding="utf-8"))

    assert documented == [f"{TIMEOUT:g}"]


def test_the_documented_options_match_the_directive(build, tmp_path):
    page = ".. kroki:: mermaid\n   :alt: A flow.\n   :wdth: 50%\n\n   graph TD; A-->B\n"
    srcdir = write_project(tmp_path / "src", REST_CONF, {"index.rst": page})

    with pytest.raises(DiagramError) as caught:
        build(srcdir)

    # The message for an unknown option lists every option the directive has.
    [listed] = re.findall(r"Options: (.+)\.$", str(caught.value))
    header, rows = markdown_table(OPTIONS_PAGE, "Option")
    assert header == ["Option", "Value", "Goes to"]
    documented = [option.strip("`") for option, *_ in rows]
    assert sorted(documented) == listed.split(", ")


def test_the_documented_usage_errors_match_the_tests():
    # A message with a placeholder must start a message that test_usage_errors.py checks.
    # A message without one must be a checked message, whole.
    tested = [expected.removeprefix("index.rst:1: ") for _, _, expected in REST]
    header, rows = markdown_table(OPTIONS_PAGE, "Condition")
    assert header == ["Condition", "Message"]
    assert len(rows) == 11
    for _condition, message in rows:
        parts = re.split(r"…|<", message.strip("`"))
        if len(parts) == 1:
            assert parts[0] in tested, parts[0]
        else:
            assert any(e.startswith(parts[0]) for e in tested), parts[0]


def test_the_documented_picture_matches_the_writer():
    [snippet] = re.findall(
        r"^```html\n(.*?)^```$", PIPELINE_PAGE.read_text(encoding="utf-8"), re.M | re.S
    )

    # The page writes <cache key> where the output holds a key's 64 hexadecimal digits.
    assert PICTURE.fullmatch(snippet.replace("<cache key>", "0" * 64).strip())


def llms_links() -> list[str]:
    return relative_link_paths(LLMS.read_text(encoding="utf-8"))


def test_llms_txt_lists_the_glossary_first():
    assert llms_links()[0] == "glossary.md"


def test_llms_txt_has_no_dead_link():
    assert [link for link in llms_links() if not (DOCS / link).is_file()] == []


def pages_on_disk() -> set[str]:
    return {
        path.relative_to(DOCS).as_posix()
        for path in DOCS.rglob("*.md")
        if "examples" not in path.parts and "_build" not in path.parts and path.name != "index.md"
    }


def test_the_toctree_names_every_page():
    [block] = re.findall(
        r"^```\{toctree\}\n(.*?)^```$", (DOCS / "index.md").read_text(encoding="utf-8"), re.M | re.S
    )
    entries = {line for line in block.splitlines() if line and not line.startswith(":")}

    assert {f"{entry}.md" for entry in entries} == pages_on_disk()


@pytest.mark.parametrize(
    ("links", "prefix"),
    [(llms_links, ""), (readme_links, "docs/")],
    ids=["llms.txt", "README"],
)
def test_a_docs_map_names_every_page(links, prefix):
    assert {f"{prefix}{page}" for page in pages_on_disk()} - set(links()) == set()
