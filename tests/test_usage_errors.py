"""Every usage error stops the build with one line that names the page and line."""

from __future__ import annotations

import pytest
from conftest import FENCE, MYST_CONF, REST_CONF, write_project

from sphinxext.kroki.errors import DiagramError

REST = [
    (
        "no type",
        ".. kroki::\n   :alt: A flow.\n\n   graph TD; A-->B\n",
        "index.rst:1: The kroki directive needs a diagram type, such as mermaid.",
    ),
    (
        "missing blank line",
        ".. kroki:: mermaid\n   graph TD; A-->B\n",
        "index.rst:1: The diagram type must be one word. If the diagram source follows the directive "
        "line, leave a blank line before it.",
    ),
    (
        "unknown type",
        ".. kroki:: mermiad\n   :alt: A flow.\n\n   graph TD; A-->B\n",
        'index.rst:1: Unknown diagram type "mermiad". Known types: actdiag, blockdiag, bpmn,',
    ),
    (
        "unknown option",
        ".. kroki:: mermaid\n   :alt: A flow.\n   :wdth: 50%\n\n   graph TD; A-->B\n",
        "index.rst:1: Unknown option :wdth:. Options: :align:, :alt:, :caption:, :class:, :file:, "
        ":height:, :width:.",
    ),
    (
        "empty option",
        ".. kroki:: mermaid\n   :alt:\n   :caption: A flow.\n\n   graph TD; A-->B\n",
        "index.rst:1: The :alt: option needs a value.",
    ),
    (
        "bad width",
        ".. kroki:: mermaid\n   :alt: A flow.\n   :width: 50 furlongs\n\n   graph TD; A-->B\n",
        'index.rst:1: Invalid :width: "50 furlongs": not a positive number or measure of one of the '
        "following units: ",
    ),
    (
        "bad align",
        ".. kroki:: mermaid\n   :alt: A flow.\n   :align: middle\n\n   graph TD; A-->B\n",
        'index.rst:1: Invalid :align: "middle": ',
    ),
    (
        "content and file",
        ".. kroki:: mermaid\n   :alt: A flow.\n   :file: flow.mmd\n\n   graph TD; A-->B\n",
        "index.rst:1: Give the diagram source as content or with :file:, not both.",
    ),
    (
        "no source",
        ".. kroki:: mermaid\n   :alt: A flow.\n",
        "index.rst:1: The kroki directive needs a diagram source: content or :file:.",
    ),
    (
        "missing file",
        ".. kroki:: mermaid\n   :alt: A flow.\n   :file: images/x.excalidraw\n",
        "index.rst:1: Cannot read diagram file images/x.excalidraw: ",
    ),
    (
        "not UTF-8",
        ".. kroki:: mermaid\n   :alt: A flow.\n   :file: latin.mmd\n",
        "index.rst:1: Cannot read diagram file latin.mmd: 'utf-8' codec can't decode",
    ),
    (
        "empty source",
        ".. kroki:: mermaid\n   :alt: A flow.\n   :file: blank.mmd\n",
        "index.rst:1: The diagram source is empty.",
    ),
    (
        "no alt or caption",
        ".. kroki:: mermaid\n\n   graph TD; A-->B\n",
        "index.rst:1: A diagram needs :alt: or :caption:. If you gave one, check the options "
        "block's syntax.",
    ),
    (
        "content right after the options",
        ".. kroki:: mermaid\n   :alt: A flow.\n   graph TD; A-->B\n",
        "index.rst:1: The kroki directive's options cannot be parsed: invalid option block.",
    ),
]


def myst(argument: str, body: str) -> str:
    return f"{FENCE}{{kroki}}{argument}\n{body}{FENCE}\n"


MYST = [
    (
        "no type",
        myst("", ":alt: A flow.\n\ngraph TD; A-->B\n"),
        "index.md:1: The kroki directive needs a diagram type, such as mermaid.",
    ),
    (
        "two words",
        myst(" mermaid flow", ":alt: A flow.\n\ngraph TD; A-->B\n"),
        "index.md:1: The diagram type must be one word.",
    ),
    (
        "unknown type",
        myst(" mermiad", ":alt: A flow.\n\ngraph TD; A-->B\n"),
        'index.md:1: Unknown diagram type "mermiad".',
    ),
    (
        "unknown option",
        myst(" mermaid", ":alt: A flow.\n:wdth: 50%\n\ngraph TD; A-->B\n"),
        "index.md:1: Unknown option :wdth:.",
    ),
    (
        "empty option",
        myst(" mermaid", ":alt: A flow.\n:caption:\n\ngraph TD; A-->B\n"),
        "index.md:1: The :caption: option needs a value.",
    ),
    (
        "bad width",
        myst(" mermaid", ":alt: A flow.\n:width: 50 furlongs\n\ngraph TD; A-->B\n"),
        'index.md:1: Invalid :width: "50 furlongs": not a positive number',
    ),
    (
        "bad align",
        myst(" mermaid", ":alt: A flow.\n:align: middle\n\ngraph TD; A-->B\n"),
        'index.md:1: Invalid :align: "middle": ',
    ),
    (
        "content and file",
        myst(" mermaid", ":alt: A flow.\n:file: flow.mmd\n\ngraph TD; A-->B\n"),
        "index.md:1: Give the diagram source as content or with :file:, not both.",
    ),
    (
        "no source",
        myst(" mermaid", ":alt: A flow.\n"),
        "index.md:1: The kroki directive needs a diagram source: content or :file:.",
    ),
    (
        "missing file",
        myst(" mermaid", ":alt: A flow.\n:file: missing.mmd\n"),
        "index.md:1: Cannot read diagram file missing.mmd: ",
    ),
    (
        "not UTF-8",
        myst(" mermaid", ":alt: A flow.\n:file: latin.mmd\n"),
        "index.md:1: Cannot read diagram file latin.mmd: 'utf-8' codec can't decode",
    ),
    (
        "empty source",
        myst(" mermaid", ":alt: A flow.\n:file: blank.mmd\n"),
        "index.md:1: The diagram source is empty.",
    ),
    (
        "no alt or caption",
        myst(" mermaid", "graph TD; A-->B\n"),
        "index.md:1: A diagram needs :alt: or :caption:. If you gave one, check the options block's syntax.",
    ),
    (
        "options block myst-parser cannot parse",
        myst(" mermaid", '---\nalt: "A flow.\n---\ngraph TD; A-->B\n'),
        "index.md:1: A diagram needs :alt: or :caption:. If you gave one, check the options block's syntax.",
    ),
]

# blank.mmd and latin.mmd are bytes, which write_project() writes unchanged. blank.mmd must keep
# its spaces, and latin.mmd is not UTF-8.
EXTRA_FILES = {"flow.mmd": "graph TD; A-->B\n", "blank.mmd": b"  \n", "latin.mmd": b"\xff\xfe\x00"}


CASES = [
    pytest.param(REST_CONF, "index.rst", page, expected, id=f"rest-{name}")
    for name, page, expected in REST
] + [
    pytest.param(MYST_CONF, "index.md", page, expected, id=f"myst-{name}")
    for name, page, expected in MYST
]


@pytest.mark.parametrize(("conf", "page_name", "page", "expected"), CASES)
def test_a_usage_error_stops_the_build(build, tmp_path, conf, page_name, page, expected):
    srcdir = write_project(tmp_path / "src", conf, {page_name: page, **EXTRA_FILES})

    with pytest.raises(DiagramError) as caught:
        build(srcdir)

    message = str(caught.value)
    assert message.startswith(expected)
    assert "\n" not in message


@pytest.mark.parametrize("language", ["en", "de", "sv"])
def test_a_duplicate_option_names_docutils_reason(build, tmp_path, language):
    # German and Swedish smart quotes would rewrite docutils' message if the check ran after them.
    page = ".. kroki:: mermaid\n   :alt: A flow.\n   :alt: Again.\n\n   graph TD; A-->B\n"
    conf = f'{REST_CONF}language = "{language}"\n'
    srcdir = write_project(tmp_path / "src", conf, {"index.rst": page})

    with pytest.raises(DiagramError) as caught:
        build(srcdir)

    message = str(caught.value)
    assert message.startswith("index.rst:1: The kroki directive's options cannot be parsed: ")
    assert 'duplicate option "alt"' in message
    assert "\n" not in message
