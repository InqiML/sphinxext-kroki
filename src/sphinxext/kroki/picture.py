"""Write the ``<picture>`` element that carries the fallback format in HTML builders."""

from __future__ import annotations

import posixpath
import urllib.parse
from typing import TYPE_CHECKING

from docutils import nodes

if TYPE_CHECKING:
    from sphinx.writers.html5 import HTML5Translator


class picture(nodes.General, nodes.Element):
    """This node becomes a ``<picture>`` element in HTML.

    It holds a :class:`picture_source` for browsers, and an ``image`` as the fallback.
    """


class picture_source(nodes.image):
    """This node becomes the ``<source>`` element of a :class:`picture`.

    It is a subclass of ``image``, so that Sphinx registers and copies its file like any other
    image. It never carries ``width``, ``height`` or ``scale``, because Sphinx would then wrap it
    in a link, as it does with every scaled image.
    """


def visit_picture(translator: HTML5Translator, node: picture) -> None:
    """Open the ``<picture>``, with any ``ids`` it took over from the diagram."""
    translator.body.append(translator.starttag(node, "picture", ""))


def depart_picture(translator: HTML5Translator, node: picture) -> None:
    """Close the ``<picture>``."""
    translator.body.append("</picture>\n")


def visit_picture_source(translator: HTML5Translator, node: picture_source) -> None:
    """Write a self-closing ``<source>`` tag and skip the node.

    EPUB needs the self-closing form, because its pages are XHTML. The URI is computed the way
    Sphinx's own ``visit_image`` computes it.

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
