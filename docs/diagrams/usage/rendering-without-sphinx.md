# Rendering without Sphinx

`render()` renders one diagram through the {term}`cache`. It calls the {term}`Kroki server` only on a miss. It needs
no Sphinx application:

```{literalinclude} ../../examples/render_example.py
:language: python
```

## The cache

The file's name is the {term}`cache key` with the output format as its suffix. A second call with the same server,
diagram type, output format and diagram source makes no request. Nothing prunes the cache, and deleting it is always
safe. An upgrade of the Kroki server does not invalidate it.

## Errors

`render()` raises `RenderError` when the server cannot be reached, answers anything but the file, or the cache file
cannot be written. An output format other than `svg`, `png`, `pdf` or `jpeg` raises `ValueError`. Both are described
in {doc}`../reference/python-api`.
