"""The extension raises ``DiagramError`` for every usage error and render failure.

This module defines the error and builds its message.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

from sphinx.errors import SphinxError
from sphinx.util import logging

if TYPE_CHECKING:
    from pathlib import Path

logger = logging.getLogger(__name__)


class DiagramError(SphinxError):
    """A diagram cannot be drawn because of a usage error or a render failure."""

    category = "Diagram error"


def diagram_error(
    srcdir: Path, source: str, line: int | None, text: str, *, log: bool = True
) -> DiagramError:
    """Build the error for the diagram at ``source:line``, logging it first unless told not to.

    The message starts with the page, relative to ``srcdir``, and the line, as in
    ``steps.md:7: <text>``. The log record carries ``steps.md:7`` as its location, so Sphinx prints
    ``steps.md:7: ERROR: <text>``. Without a line, the location is ``steps.md:`` with its trailing
    colon, because Sphinx would take a location without a colon for a docname and look it up.

    Args:
        srcdir: The project's source directory.
        source: The page's path, as docutils recorded it.
        line: The line, or ``None`` when docutils recorded none.
        text: What went wrong, without the page and line, which this function adds.
        log: False when docutils has already logged the cause.

    Returns:
        The error, for the caller to raise.
    """
    page = os.path.relpath(source, srcdir)
    place = f"{page}:{line}" if line is not None else f"{page}:"
    if log:
        logger.error(text, location=place)
    prefix = f"{place}:" if line is not None else place
    return DiagramError(f"{prefix} {text}")
