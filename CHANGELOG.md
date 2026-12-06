# Changelog

## 0.1.0 (unreleased)

- The `kroki` directive takes the diagram type as its argument, and the diagram source inline or in `:file:`. Its
  other options are `:alt:`, `:caption:`, `:width:`, `:height:`, `:align:` and `:class:`.
- Each builder gets the first output format it accepts that Kroki offers for the diagram type.
- `kroki_html_fallback_formats` writes a `<picture>` with a PNG or JPEG fallback in HTML builders.
- `kroki_cache_dir` moves the cache to a directory of your choice, so images committed beside the pages build
  offline.
- `render()` works without Sphinx, and keeps an atomic cache keyed by the request.
- Every usage error and render failure stops the build with the page and line.
- The README is the documentation. It shows example diagrams with the images that kroki.io draws from them, and the
  tests build its examples and check its tables against the code.
