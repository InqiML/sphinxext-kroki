import sys
from pathlib import Path

from docutils import nodes

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

project = "sphinxext-kroki"
extensions = ["myst_parser", "sphinx.ext.autodoc", "sphinx.ext.napoleon", "sphinx_llm.txt"]
exclude_patterns = ["_build", "examples"]
napoleon_numpy_docstring = False
autodoc_typehints = "description"


def visit_abbreviation(translator, node):
    """Keep an abbreviation's text, such as the * before keyword-only parameters."""


def setup(app):
    # sphinx-markdown-builder 0.6.11 has no visitor for abbreviation and drops the node.
    app.add_node(nodes.abbreviation, override=True, markdown=(visit_abbreviation, None))
