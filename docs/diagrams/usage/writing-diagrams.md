# Writing diagrams

## Enabling the extension

Add `sphinxext.kroki` to `extensions` in `conf.py`. A MyST project lists `myst_parser` too. The MyST example's
`conf.py` also sets a {term}`fallback format`, which {doc}`exporting-to-office-formats` explains:

```{literalinclude} ../../examples/myst/conf.py
:language: python
```

## A diagram in MyST

The {term}`diagram type` is the directive's argument. The {term}`diagram source` is its content, or the file that
`:file:` names:

```{literalinclude} ../../examples/myst/index.md
:language: markdown
```

## A diagram in reST

```{literalinclude} ../../examples/rest/index.rst
:language: rst
```

## Inline diagram source or a file

Give the diagram source as the directive's content or with `:file:`, never both. A relative path starts at the
page's directory. A path that starts with `/` starts at the source directory. The path
follows `..` and symbolic links, as `literalinclude` does, so it can name a file outside the source directory. When
the file changes, Sphinx reads the page again and renders the diagram again.

## Alt text and captions

`:alt:` gives the image's alt text. Without it, the caption's plain text serves as alt text. A diagram needs one of
the two. `:caption:` takes one line of inline markup and puts the diagram in a figure.

## Labels

A label before the directive gives the diagram an anchor: `(flow)=` in MyST, `.. _flow:` in reST.
`{ref}` in MyST, or `:ref:` in reST, links to it with an explicit title. With a caption, `{numref}` or `:numref:`
links to it by its number.

## What a no-image builder shows

A {term}`no-image builder`, such as `text` or sphinx-llm's `llms-markdown`, shows the diagram source as a
literal block. It calls no Kroki server.

Every option and every usage error is listed in {doc}`../reference/directive-options`.
