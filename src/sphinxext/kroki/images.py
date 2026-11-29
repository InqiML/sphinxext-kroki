"""The write phase: each ``diagram`` node becomes what the current builder can show."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from docutils import nodes
from sphinx.errors import ConfigError

from sphinxext.kroki.directive import diagram
from sphinxext.kroki.errors import DiagramError, diagram_error
from sphinxext.kroki.formats import KROKI_FORMATS, MIME_TYPES, primary_format
from sphinxext.kroki.render import CacheWriteError, RenderError, render

if TYPE_CHECKING:
    from sphinx.application import Sphinx
    from sphinx.config import Config

TIMEOUT = 30.0
"""Seconds to wait for Kroki's connection and for each read: Sphinx's own ``linkcheck_timeout``."""


def check_settings(app: Sphinx, config: Config) -> None:
    """Refuse a ``kroki_url`` that cannot work, at ``config-inited``.

    Args:
        app: The Sphinx application.
        config: The project's configuration.

    Raises:
        ConfigError: For an address without an ``http`` or ``https`` scheme and a host.
    """
    address = urlsplit(config.kroki_url)
    if address.scheme not in ("http", "https") or not address.netloc:
        message = (
            f"kroki_url must be an http or https address with a host, not {config.kroki_url!r}."
        )
        raise ConfigError(message)


def place_diagrams(app: Sphinx, doctree: nodes.document, docname: str) -> None:
    """Replace each ``diagram`` node with what the current builder can show, at ``doctree-resolved``.

    A builder that accepts no image types gets the diagram source as a literal block, and Kroki is
    not called. Any other builder gets an ``image`` node in the first format it accepts that Kroki
    offers. docutils' ``replace_self()`` moves the node's ``ids`` and ``names`` to the replacement,
    so a label before the diagram keeps its anchor.

    Args:
        app: The Sphinx application.
        doctree: The resolved doctree of a page, or of an assembled document.
        docname: The page, or the root page of an assembled document.

    Raises:
        DiagramError: For a render failure, with the diagram's page and line.
    """
    for node in list(doctree.findall(diagram)):
        node.replace_self(_replacement(app, node, docname))


def _replacement(app: Sphinx, node: diagram, docname: str) -> nodes.Element:
    diagram_type = node["diagram_type"]
    accepted = list(app.builder.supported_image_types)
    if not accepted:
        block = nodes.literal_block(node["diagram_source"], node["diagram_source"])
        block["language"] = diagram_type
        return block
    output_format = primary_format(diagram_type, accepted)
    if output_format is None:
        offered = ", ".join(KROKI_FORMATS[diagram_type])
        raise _failure(
            app,
            node,
            f"The {app.builder.name} builder accepts {', '.join(accepted)}, "
            f"and Kroki renders {diagram_type} only as {offered}.",
        )
    return _image(node, output_format, _rendered(app, node, docname, output_format))


def _rendered(app: Sphinx, node: diagram, docname: str, output_format: str) -> str:
    try:
        path = render(
            node["diagram_type"],
            output_format,
            node["diagram_source"],
            server=app.config.kroki_url,
            cache_dir=Path(app.doctreedir) / "kroki",
            timeout=TIMEOUT,
        )
    except CacheWriteError as error:
        text = f"Cannot render the {node['diagram_type']} diagram as {output_format}: {error}"
        raise _failure(app, node, text) from error
    except RenderError as error:
        text = (
            f"Kroki at {app.config.kroki_url} could not render the {node['diagram_type']} "
            f"diagram as {output_format}: {error}"
        )
        raise _failure(app, node, text) from error
    app.env.images.add_file(docname, str(path))
    return str(path)


def _image(node: diagram, output_format: str, path: str) -> nodes.image:
    image = nodes.image(uri=path, candidates={MIME_TYPES[output_format]: path}, alt=node["alt"])
    for name in ("width", "height", "align"):
        if name in node:
            image[name] = node[name]
    image["classes"].extend(node["image_classes"])
    return image


def _failure(app: Sphinx, node: diagram, text: str) -> DiagramError:
    return diagram_error(Path(app.srcdir), node.source, node.line, text)
