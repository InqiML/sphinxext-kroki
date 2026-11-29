"""Kroki diagrams in Sphinx: a cached render function and the ``kroki`` directive.

Add ``"sphinxext.kroki"`` to ``extensions`` in ``conf.py``. The render function,
:func:`sphinxext.kroki.render.render`, also works without Sphinx.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sphinx.application import Sphinx

__version__ = "0.1.0"


def setup(app: Sphinx) -> dict[str, Any]:
    """Register the ``kroki`` directive, its setting and its event handlers.

    The Sphinx parts are imported here, not at module level, so that importing
    :mod:`sphinxext.kroki.render` loads neither Sphinx nor docutils.

    Args:
        app: The Sphinx application.

    Returns:
        The extension's version, environment version and parallel safety.
    """
    from sphinxext.kroki import directive, images

    app.add_config_value("kroki_url", "https://kroki.io", "env", types=str)
    app.add_directive("kroki", directive.KrokiDirective)
    app.add_node(directive.diagram)
    app.connect("config-inited", images.check_settings)
    app.add_transform(directive.CheckOptionBlocks)
    app.connect("doctree-resolved", images.place_diagrams)
    return {
        "version": __version__,
        "env_version": 1,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
