# Changelog

## 0.1.0 (unreleased)

- The `kroki` directive: the diagram type as its argument, the diagram source inline or in `:file:`, and the options
  `:alt:`, `:caption:`, `:width:`, `:height:`, `:align:` and `:class:`.
- Each builder gets the first output format it accepts that Kroki offers for the diagram type.
- `kroki_html_fallback_formats` writes a `<picture>` with a PNG or JPEG fallback in HTML builders.
- `render()`, usable without Sphinx, with an atomic cache keyed by the request.
- Every usage error and render failure stops the build with the page and line.
