"""Importing ``sphinxext.kroki.render`` loads neither Sphinx nor docutils."""

import subprocess
import sys

CODE = (
    "import sys, sphinxext.kroki.render; "
    "print(sorted(m for m in sys.modules if m.partition('.')[0] in ('sphinx', 'docutils')))"
)


def test_the_render_module_loads_no_sphinx():
    # Run a fresh interpreter, because the other tests load Sphinx into this one.
    result = subprocess.run(
        [sys.executable, "-c", CODE], capture_output=True, text=True, check=True
    )

    assert result.stdout.strip() == "[]"
