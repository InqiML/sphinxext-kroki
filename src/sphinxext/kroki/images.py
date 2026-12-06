"""In the write phase, each ``diagram`` node becomes what the current builder can show."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from docutils import nodes
from sphinx.errors import ConfigError

from sphinxext.kroki.directive import diagram
from sphinxext.kroki.errors import DiagramError, diagram_error
from sphinxext.kroki.formats import KROKI_FORMATS, MIME_TYPES, primary_format
from sphinxext.kroki.picture import picture, picture_source
from sphinxext.kroki.render import CacheWriteError, RenderError, render

if TYPE_CHECKING:
    from sphinx.application import Sphinx
    from sphinx.config import Config

TIMEOUT = 30.0
"""The extension waits this many seconds for the connection to Kroki and for each read.

It is the same as the default of Sphinx's own ``linkcheck_timeout``, which is 30 seconds in
Sphinx 9.2.
"""

_FALLBACK_FORMATS = ("png", "jpeg")


def check_settings(app: Sphinx, config: Config) -> None:
    """Refuse a ``kroki_url`` or ``kroki_html_fallback_formats`` that cannot work.

    Sphinx calls this at ``config-inited``.

    Args:
        app: The Sphinx application.
        config: The project's configuration.

    Raises:
        ConfigError: For an address without an ``http`` or ``https`` scheme and a host, or for a
            fallback entry with an unknown diagram type, a format other than ``png`` or ``jpeg``,
            or a format Kroki does not offer for that type. SVG is never a fallback, because it is
            always the primary format in HTML builders.
    """
    address = urlsplit(config.kroki_url)
    if address.scheme not in ("http", "https") or not address.netloc:
        message = (
            f"kroki_url must be an http or https address with a host, not {config.kroki_url!r}."
        )
        raise ConfigError(message)
    for diagram_type, output_format in config.kroki_html_fallback_formats.items():
        if diagram_type not in KROKI_FORMATS:
            message = (
                f"kroki_html_fallback_formats names an unknown diagram type, {diagram_type!r}."
            )
            raise ConfigError(message)
        if output_format not in _FALLBACK_FORMATS:
            message = (
                f"kroki_html_fallback_formats: the fallback for {diagram_type} "
                f"must be png or jpeg, not {output_format!r}."
            )
            raise ConfigError(message)
        offered = KROKI_FORMATS[diagram_type]
        if output_format not in offered:
            message = (
                f"kroki_html_fallback_formats: Kroki renders {diagram_type} only as "
                f"{', '.join(offered)}, not as {output_format}."
            )
            raise ConfigError(message)


def place_diagrams(app: Sphinx, doctree: nodes.document, docname: str) -> None:
    """Replace each ``diagram`` node with what the current builder can show.

    Sphinx calls this at ``doctree-resolved``. A builder that accepts no image types gets the
    diagram source as a literal block, and Kroki is not called. Any other builder gets an ``image``
    node in the first format it accepts that Kroki offers. docutils' ``replace_self()`` moves the
    node's ``ids`` and ``names`` to the replacement, so a label before the diagram keeps its anchor.

    In an HTML builder, a diagram whose type is listed in ``kroki_html_fallback_formats`` becomes
    a ``picture`` node. Its ``picture_source`` holds the primary format for browsers, and its
    ``image`` holds the fallback for converters that read HTML, such as pandoc.

    Args:
        app: The Sphinx application.
        doctree: The resolved doctree of a page, or of an assembled document.
        docname: The page, or the root page of an assembled document.

    Raises:
        DiagramError: For a render failure. Its message names the diagram's page and line.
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
    path = _rendered(app, node, docname, output_format)
    fallback = None
    if app.builder.format == "html":
        fallback = app.config.kroki_html_fallback_formats.get(diagram_type)
    if fallback is None:
        return _image(node, output_format, path)
    mime_type = MIME_TYPES[output_format]
    source = picture_source(uri=path, candidates={mime_type: path}, mime_type=mime_type)
    fallback_image = _image(node, fallback, _rendered(app, node, docname, fallback))
    fallback_image["classes"].append("no-scaled-link")
    return picture("", source, fallback_image)


def _cache_dir(app: Sphinx) -> Path:
    """Return the cache directory.

    A relative ``kroki_cache_dir`` starts at the configuration directory. When the setting is
    ``None``, the cache is the ``kroki`` directory inside the doctree directory.
    """
    if app.config.kroki_cache_dir is None:
        return Path(app.doctreedir) / "kroki"
    return Path(app.confdir) / app.config.kroki_cache_dir


def _rendered(app: Sphinx, node: diagram, docname: str, output_format: str) -> str:
    try:
        path = render(
            node["diagram_type"],
            output_format,
            node["diagram_source"],
            server=app.config.kroki_url,
            cache_dir=_cache_dir(app),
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
