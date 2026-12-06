"""This extension draws Kroki diagrams in Sphinx.

It provides the ``kroki`` directive and a render function that keeps a cache. To use the
extension, add ``"sphinxext.kroki"`` to ``extensions`` in ``conf.py``. The render function,
:func:`sphinxext.kroki.render.render`, also works without Sphinx.
"""

from __future__ import annotations

from pathlib import PosixPath, WindowsPath
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sphinx.application import Sphinx

__version__ = "0.1.0"


def setup(app: Sphinx) -> dict[str, Any]:
    """Register the ``kroki`` directive, its settings, its nodes and its event handlers.

    The Sphinx parts are imported here, not at module level, so that importing
    :mod:`sphinxext.kroki.render` loads neither Sphinx nor docutils.

    Args:
        app: The Sphinx application.

    Returns:
        A dictionary with the extension's version, its environment version, and whether it is
        safe for parallel reading and writing.
    """
    from sphinxext.kroki import directive, images, picture

    app.add_config_value("kroki_url", "https://kroki.io", "env", types=str)
    # Sphinx compares a value's exact type with these, and Path() makes a PosixPath or a WindowsPath.
    path_types = frozenset({str, PosixPath, WindowsPath, type(None)})
    app.add_config_value("kroki_cache_dir", None, "html", types=path_types)
    app.add_config_value("kroki_html_fallback_formats", {}, "html", types=dict)
    app.add_directive("kroki", directive.KrokiDirective)
    app.add_node(directive.diagram)
    app.add_node(picture.picture, html=(picture.visit_picture, picture.depart_picture))
    app.add_node(picture.picture_source, html=(picture.visit_picture_source, None))
    app.connect("config-inited", images.check_settings)
    app.add_transform(directive.CheckOptionBlocks)
    app.connect("doctree-resolved", images.place_diagrams)
    return {
        "version": __version__,
        "env_version": 1,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
