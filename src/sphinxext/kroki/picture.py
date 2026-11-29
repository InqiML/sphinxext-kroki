"""The ``<picture>`` element that carries an HTML builder's fallback format."""

from __future__ import annotations

import posixpath
import urllib.parse
from typing import TYPE_CHECKING

from docutils import nodes

if TYPE_CHECKING:
    from sphinx.writers.html5 import HTML5Translator


class picture(nodes.General, nodes.Element):
    """A ``<picture>``: a :class:`picture_source` for browsers, and an ``image`` as the fallback."""


class picture_source(nodes.image):
    """The ``<source>`` of a :class:`picture`.

    A subclass of ``image``, so that Sphinx registers and copies its file like any image. It never
    carries ``width``, ``height`` or ``scale``: Sphinx's scaled-image pass would wrap it in a link.
    """


def visit_picture(translator: HTML5Translator, node: picture) -> None:
    """Open the ``<picture>``, with any ``ids`` it took over from the diagram."""
    translator.body.append(translator.starttag(node, "picture", ""))


def depart_picture(translator: HTML5Translator, node: picture) -> None:
    """Close the ``<picture>``."""
    translator.body.append("</picture>\n")


def visit_picture_source(translator: HTML5Translator, node: picture_source) -> None:
    """Write a self-closed ``<source>``, which EPUB's XHTML needs, and skip the node.

    The URI is computed the way Sphinx's own ``visit_image`` computes it.

    Raises:
        SkipNode: Always, so that no ``<img>`` is written for it.
    """
    uri = node["uri"]
    if uri in translator.builder.images:
        uri = posixpath.join(
            translator.builder.imgpath, urllib.parse.quote(translator.builder.images[uri])
        )
    translator.body.append(
        translator.emptytag(node, "source", "", srcset=uri, type=node["mime_type"])
    )
    raise nodes.SkipNode
