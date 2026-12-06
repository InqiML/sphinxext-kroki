"""List the output formats that Kroki offers for each diagram type, and choose one for a builder."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

MIME_TYPES: dict[str, str] = {
    "svg": "image/svg+xml",
    "png": "image/png",
    "pdf": "application/pdf",
    "jpeg": "image/jpeg",
}
"""This maps each output format to the MIME type that Kroki answers it with."""

_SVG = ("svg",)
_SVG_PNG = ("svg", "png")
_SVG_PNG_PDF = ("svg", "png", "pdf")
_SVG_PNG_PDF_JPEG = ("svg", "png", "pdf", "jpeg")

KROKI_FORMATS: dict[str, tuple[str, ...]] = {
    **dict.fromkeys(
        ("actdiag", "blockdiag", "nwdiag", "packetdiag", "rackdiag", "seqdiag"), _SVG_PNG_PDF
    ),
    **dict.fromkeys(
        (
            "bpmn",
            "bytefield",
            "d2",
            "dbml",
            "excalidraw",
            "goat",
            "lini",
            "nomnoml",
            "pikchr",
            "svgbob",
            "wavedrom",
        ),
        _SVG,
    ),
    **dict.fromkeys(("c4plantuml", "plantuml", "structurizr"), _SVG_PNG_PDF),
    **dict.fromkeys(("diagramsnet", "ditaa", "mermaid", "symbolator", "wireviz"), _SVG_PNG),
    **dict.fromkeys(("dot", "erd", "graphviz", "tikz"), _SVG_PNG_PDF_JPEG),
    "umlet": ("svg", "png", "jpeg"),
    **dict.fromkeys(("vega", "vegalite"), _SVG_PNG_PDF),
}
"""This lists Kroki v0.37.1's output formats for each diagram type.

The formats were read from each service's ``getSupportedFormats()``, and the diagram types from
the names that ``Server.java`` registers. Kroki also offers ``txt``, ``utxt`` and ``base64`` for
some types, but this table leaves them out.
"""


def primary_format(diagram_type: str, accepted_mime_types: Sequence[str]) -> str | None:
    """Return the first format a builder accepts that Kroki offers for a diagram type.

    Args:
        diagram_type: A key of :data:`KROKI_FORMATS`.
        accepted_mime_types: The builder's ``supported_image_types``, in its order of preference.

    Returns:
        The output format, or ``None`` when the builder accepts none of the type's formats.

    Raises:
        KeyError: If ``diagram_type`` is not in :data:`KROKI_FORMATS`. The directive refuses such a
            type before this is called.
    """
    offered = KROKI_FORMATS[diagram_type]
    for mime_type in accepted_mime_types:
        for output_format in offered:
            if MIME_TYPES[output_format] == mime_type:
                return output_format
    return None
