"""The ``kroki`` directive checks one diagram in the read phase and leaves a ``diagram`` node."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.transforms import SphinxTransform
from sphinx.util.docutils import SphinxDirective

from sphinxext.kroki.errors import DiagramError, diagram_error
from sphinxext.kroki.formats import KROKI_FORMATS

if TYPE_CHECKING:
    from collections.abc import Callable


class diagram(nodes.General, nodes.Element):
    """This node holds one diagram as the directive accepted it, until the write phase replaces it.

    The class name is in lower case because docutils names its node classes that way.
    """


def _align(value: str) -> str:
    return directives.choice(value, ("left", "center", "right"))


_CONVERTERS: dict[str, Callable[[str], Any]] = {
    "align": _align,
    "alt": directives.unchanged,
    "caption": directives.unchanged,
    "class": directives.class_option,
    "file": directives.path,
    "height": directives.length_or_unitless,
    "width": directives.length_or_percentage_or_unitless,
}


class _AnyOption(dict):
    """This option spec accepts every option name, so that ``run()`` can report an unknown one.

    It works because docutils' ``assemble_option_dict`` and myst-parser 5.2.0 both look options up
    by subscript, and a subscript with an unknown name reaches ``__missing__``.
    """

    def __missing__(self, name: str) -> Callable[[str | None], str]:
        return directives.unchanged


def _one_line(text: str) -> str:
    return " ".join(text.split())


class KrokiDirective(SphinxDirective):
    """The ``kroki`` directive takes a diagram type and a diagram source.

    The diagram type is the directive's argument. The diagram source is the directive's content,
    or the file that the ``:file:`` option names.

    If docutils and MyST checked the argument and the options, each would report a bad value before
    ``run()`` in its own way, and drop the directive or the option. So every value reaches
    ``run()`` unchecked, and ``run()`` raises :class:`~sphinxext.kroki.errors.DiagramError` for
    each usage error.
    """

    has_content = True
    required_arguments = 0
    optional_arguments = 1
    final_argument_whitespace = True
    option_spec: ClassVar[dict[str, Callable[[str | None], str]]] = _AnyOption(
        dict.fromkeys(_CONVERTERS, directives.unchanged)
    )

    def run(self) -> list[nodes.Node]:
        """Check the diagram and return its ``diagram`` node, in a figure when it has a caption.

        Returns:
            A one-element list that holds the ``diagram`` node, or a ``figure`` that holds the
            node and its caption.

        Raises:
            DiagramError: For every usage error. Its message names the page and line.
        """
        diagram_type = self._diagram_type()
        options = self._options()
        source = self._source(options.get("file"))
        caption = options.get("caption")
        if "alt" not in options and caption is None:
            raise self._error(
                "A diagram needs :alt: or :caption:. If you gave one, check the options block's syntax."
            )
        node = diagram(
            diagram_type=diagram_type, diagram_source=source, image_classes=options.get("class", [])
        )
        for name in ("width", "height"):
            if name in options:
                node[name] = options[name]
        self.set_source_info(node)
        if caption is None:
            node["alt"] = options["alt"]
            if "align" in options:
                node["align"] = options["align"]
            return [node]
        inline, messages = self.parse_inline(caption)
        caption_node = nodes.caption(caption, "", *inline)
        caption_node.extend(messages)
        self.set_source_info(caption_node)
        node["alt"] = options.get("alt") or caption_node.astext()
        figure = nodes.figure("", node, caption_node)
        if "align" in options:
            figure["align"] = options["align"]
        self.set_source_info(figure)
        return [figure]

    def _error(self, text: str) -> DiagramError:
        source, line = self.get_source_info()
        return diagram_error(Path(self.env.srcdir), source, line, text)

    def _diagram_type(self) -> str:
        if not self.arguments:
            raise self._error("The kroki directive needs a diagram type, such as mermaid.")
        diagram_type = self.arguments[0]
        if len(diagram_type.split()) > 1:
            raise self._error(
                "The diagram type must be one word. If the diagram source follows the directive "
                "line, leave a blank line before it."
            )
        if diagram_type not in KROKI_FORMATS:
            known = ", ".join(sorted(KROKI_FORMATS))
            raise self._error(f'Unknown diagram type "{diagram_type}". Known types: {known}.')
        return diagram_type

    def _options(self) -> dict[str, Any]:
        unknown = sorted(set(self.options) - set(_CONVERTERS))
        if unknown:
            names = ", ".join(f":{name}:" for name in sorted(_CONVERTERS))
            raise self._error(f"Unknown option :{unknown[0]}:. Options: {names}.")
        options = {}
        for name, value in self.options.items():
            if not value:
                raise self._error(f"The :{name}: option needs a value.")
            try:
                options[name] = _CONVERTERS[name](value)
            except ValueError as error:
                reason = _one_line(str(error))
                raise self._error(f'Invalid :{name}: "{value}": {reason}') from error
        return options

    def _source(self, file: str | None) -> str:
        if file is not None and self.content:
            raise self._error("Give the diagram source as content or with :file:, not both.")
        if file is not None:
            relative, absolute = self.env.relfn2path(file)
            self.env.note_dependency(relative)
            try:
                source = Path(absolute).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as error:
                reason = _one_line(str(error))
                raise self._error(f"Cannot read diagram file {file}: {reason}") from error
        elif self.content:
            source = "\n".join(self.content)
        else:
            raise self._error("The kroki directive needs a diagram source: content or :file:.")
        if not source.strip():
            raise self._error("The diagram source is empty.")
        return source


_OPTIONS_BLOCK_ERROR = re.compile(r'Error in "(?i:kroki)" directive:')


class CheckOptionBlocks(SphinxTransform):
    """This transform stops the build where docutils dropped a ``kroki`` directive.

    docutils drops a directive whose options block it cannot parse. It reports the block itself,
    before the directive runs, and leaves a system message in the directive's place.

    This transform runs at priority 700. That is before Sphinx's smart-quotes transform (priority
    750) rewrites the quotes in the message into those of the project's language, and before
    Sphinx removes system messages. The directive name is matched without regard to case, because
    docutils looks names up in lower case but writes the name as typed.
    """

    default_priority = 700

    def apply(self, **kwargs: Any) -> None:
        """Raise at the first system message that docutils wrote for a ``kroki`` options block.

        Args:
            **kwargs: Unused. docutils passes none.

        Raises:
            DiagramError: For the first such message. Its text names the message's page and line.
        """
        for message in self.document.findall(nodes.system_message):
            if message.get("level") != 3:
                continue
            paragraph = next(iter(message.findall(nodes.paragraph)), None)
            if paragraph is None:
                continue
            text = paragraph.astext()
            match = _OPTIONS_BLOCK_ERROR.match(text)
            if match is None:
                continue
            reason = _one_line(text[match.end() :]).rstrip(".")
            raise diagram_error(
                Path(self.env.srcdir),
                message.get("source"),
                message.get("line"),
                f"The kroki directive's options cannot be parsed: {reason}.",
                log=False,
            )
