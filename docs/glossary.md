# Glossary

```{glossary}
diagram
  A picture that Kroki draws from text.

diagram type
  Kroki's name for a diagram language, such as `mermaid` or `excalidraw`.

diagram source
  The text that describes one diagram.

Kroki server
  The HTTP service that draws diagrams, at the address that `kroki_url` names. The default is `https://kroki.io`.

output format
  A file format that Kroki returns: `svg`, `png`, `pdf` or `jpeg`.

format table
  The extension's table of the output formats that Kroki offers for each diagram type.

render
  To produce a diagram's file in one output format, through the cache. A cache miss makes one call to the Kroki server.

cache
  The directory of rendered files, with one file for each cache key.

cache key
  The SHA-256 digest of the Kroki server's address, the diagram type, the output format and the diagram source.

builder
  Sphinx's producer of one output, such as `html`, `singlehtml` or `latex`.

accepted image types
  A builder's `supported_image_types`: the MIME types that it can embed, in its order of preference.

HTML builder
  A builder whose `format` is `html`. Among Sphinx's own, these are `html`, `dirhtml`, `singlehtml` and `epub`.

no-image builder
  A builder with no accepted image types. Examples are `text`, `man`, `gettext`, `linkcheck`,
  sphinx-markdown-builder's `markdown` and sphinx-llm's `llms-markdown`.

primary format
  The output format that is chosen for a diagram from the current builder's accepted image types.

fallback format
  A second output format that an HTML builder writes for one diagram type, for HTML-reading converters.

HTML-reading converter
  A program that reads HTML and takes each picture from its `<img>` element, such as pandoc.

office export
  Sphinx `singlehtml`, then pandoc to ODT and DOCX, then LibreOffice to PDF.

read phase
  Sphinx's first phase. It parses each page into a doctree and caches it.

write phase
  Sphinx's second phase. It resolves each doctree for the current builder and writes the output.

image options
  The directive's `:alt:`, `:width:`, `:height:`, `:align:` and `:class:`.

usage error
  A mistake in one use of the directive, found in the read phase.

render failure
  Anything in the write phase that stops a diagram from appearing: a failed render, or a builder that accepts none
  of the type's output formats.
```
