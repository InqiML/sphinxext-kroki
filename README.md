# sphinxext-kroki

A Sphinx extension that draws your text diagrams through Kroki, in the format each builder accepts.

Put Mermaid, PlantUML, Graphviz, Excalidraw or any other diagram type of [Kroki](https://kroki.io) in a page, in MyST
Markdown or reStructuredText. At build time a Kroki server draws each diagram, and the extension caches the image.
HTML builders get SVG, LaTeX gets PDF or PNG, and a pandoc export can take PNG. The cache is keyed by the diagram
source, so an image never lags behind it. A diagram that cannot be drawn stops the build with its page and line.

Each image below is what kroki.io draws from the diagram source above it.

````markdown
```{kroki} mermaid
:alt: Docs with diagrams go through sphinx-build to an HTML site and a PDF manual.

%%{init: {"themeVariables": {"lineColor": "#888888"}}}%%
flowchart LR
  docs["Docs with diagrams"] --> build["sphinx-build"]
  build --> site["HTML site"]
  build --> manual["PDF manual"]
```
````

![Docs with diagrams go through sphinx-build to an HTML site and a PDF manual.](https://raw.githubusercontent.com/InqiML/sphinxext-kroki/main/images/docs-pipeline-18971bac6978.png)

Kroki draws Mermaid on a transparent background, so dark arrows vanish on a dark page. The `%%{init}%%` line makes
them grey.

````markdown
```{kroki} plantuml
:alt: The HTML build asks the Kroki server for SVG, and the LaTeX build asks it for PDF.

@startuml
"HTML build" -> "Kroki server": diagram source, as SVG
"Kroki server" --> "HTML build": SVG
"LaTeX build" -> "Kroki server": diagram source, as PDF
"Kroki server" --> "LaTeX build": PDF
@enduml
```
````

![The HTML build asks the Kroki server for SVG, and the LaTeX build asks it for PDF.](https://raw.githubusercontent.com/InqiML/sphinxext-kroki/main/images/builder-formats-c0c4f53acdd1.svg)

## Install

```bash
pip install sphinxext-kroki
```

Add the extension to `conf.py`. Projects with MyST pages need [myst-parser](https://pypi.org/project/myst-parser/)
too:

```python
extensions = ["myst_parser", "sphinxext.kroki"]
```

## Quick start

A diagram is a `kroki` directive in a page. Its argument is the diagram type. The diagram source follows the options,
after a blank line. Every diagram needs `:alt:` or `:caption:`.

In MyST Markdown:

````markdown
```{kroki} graphviz
:alt: Node a points to node b.

digraph { a -> b }
```
````

In reStructuredText:

```rst
.. kroki:: graphviz
   :alt: Node a points to node b.

   digraph { a -> b }
```

Both draw this:

![Node a points to node b.](https://raw.githubusercontent.com/InqiML/sphinxext-kroki/main/images/quick-start-0e2fa974fba5.svg)

Then build as usual, for example with `sphinx-build -M html docs docs/_build`. The build needs network access to the
Kroki server.

## The kroki directive

The diagram type is one of Kroki's, such as `mermaid`, `plantuml`, `graphviz` or `excalidraw`. An unknown type stops
the build and lists the known ones.

The directive's content is the diagram source. `:file:` reads the diagram source from a file instead, and a directive
cannot have both. The path may use `..` and symbolic links, as `literalinclude`'s does, so the file can lie outside
the source directory. When the file changes, Sphinx reads the page again and draws the diagram again.

| Option | Value | Effect |
|---|---|---|
| `:file:` | a path, relative to the page, or to the source directory with a leading `/` | reads the diagram source from this file |
| `:alt:` | text | sets the image's alt text |
| `:caption:` | one line of inline markup | puts the image in a figure with this caption |
| `:width:` | a length, a percentage or a unitless number | sets the image's width |
| `:height:` | a length or a unitless number | sets the image's height |
| `:align:` | `left`, `center` or `right` | aligns the figure, or the image when there is no caption |
| `:class:` | class names | adds these classes to the image |

Without `:alt:`, the caption's text is the alt text. A label before the directive gives the diagram an anchor:
`(flow)=` in MyST, `.. _flow:` in reST. With a caption and `numfig = True`, `{numref}` and `:numref:` link to it by
its number.

A mistake in a directive stops the build with the page and line, with or without `-W`. So does a diagram that the
Kroki server cannot draw, and Kroki's answer follows on the next lines of the message. The error is
`sphinxext.kroki.errors.DiagramError`, and `sphinx-build` exits with status 2. A warning would not be enough. Under
`-W`, Sphinx would keep its cached environment, and the next build would pass without the diagram. Parallel builds
with `-j` work.

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `kroki_url` | `"https://kroki.io"` | the Kroki server's address: `http` or `https`, a host, and an optional path prefix |
| `kroki_html_fallback_formats` | `{}` | a fallback format per diagram type for HTML builders, such as `{"mermaid": "png"}` |

The build refuses a `kroki_url` without an `http` or `https` scheme and a host. Each connection attempt and each read
waits at most 30 seconds. Neither the DNS lookup nor the whole request has a limit. The timeout is not a setting.

The cache is the `kroki` directory in Sphinx's doctree directory. With `sphinx-build -M`, as `make` runs it, that is
`<build directory>/doctrees/kroki`. With `-b`, it is `<output directory>/.doctrees/kroki`. Each file is named by a hash
of the server's address, the diagram type, the format and the diagram source. A later build reuses the file without a
request, and so does another builder that needs the same format. Nothing prunes the cache, and deleting it is always
safe. Delete it to draw every diagram again, for example after the Kroki server is upgraded.

## Output formats

Each builder gets the first format, in the builder's own order of preference, that Kroki offers for the diagram type.
For three common types:

| Builder | Mermaid | PlantUML | Excalidraw |
|---|---|---|---|
| `html`, `dirhtml`, `singlehtml`, `epub` | SVG | SVG | SVG |
| `latex` | PNG | PDF | error |
| `texinfo` | PNG | PNG | error |
| `text`, `man`, `gettext`, `linkcheck` | source | source | source |

"error" means the build stops at the diagram. "source" means the builder shows the diagram source as a literal block,
and no Kroki server is called. Third-party builders without images, such as sphinx-markdown-builder's `markdown`, do
the same.

Kroki v0.37.1 offers these formats:

| Diagram types | SVG | PNG | PDF | JPEG |
|---|---|---|---|---|
| `actdiag`, `blockdiag`, `nwdiag`, `packetdiag`, `rackdiag`, `seqdiag` | yes | yes | yes | |
| `bpmn`, `bytefield`, `d2`, `dbml`, `excalidraw`, `goat`, `lini`, `nomnoml`, `pikchr`, `svgbob`, `wavedrom` | yes | | | |
| `c4plantuml`, `plantuml`, `structurizr` | yes | yes | yes | |
| `diagramsnet`, `ditaa`, `mermaid`, `symbolator`, `wireviz` | yes | yes | | |
| `dot`, `erd`, `graphviz`, `tikz` | yes | yes | yes | yes |
| `umlet` | yes | yes | | yes |
| `vega`, `vegalite` | yes | yes | yes | |

So LaTeX and Texinfo builds cannot show a type that Kroki draws only as SVG.

## Exporting to office formats

pandoc converts a `singlehtml` build to DOCX or ODT, and LibreOffice converts those to PDF. pandoc takes each image
from its `<img>` element. Mermaid's SVG draws its labels as HTML inside `foreignObject` and styles its shapes with CSS.
LibreOffice draws neither. So give Mermaid a PNG fallback in `conf.py`:

```python
kroki_html_fallback_formats = {"mermaid": "png"}
```

HTML builders then write each Mermaid diagram as a `<picture>`. A browser shows its SVG, and pandoc takes its PNG. So
one `singlehtml` build serves both the site and the export. PlantUML's SVG works in LibreOffice as it is. A fallback
must be `png` or `jpeg`, and Kroki must offer it for the diagram type. SVG-only types, such as Excalidraw, cannot have
one.

Excalidraw draws its labels in its hand font, Virgil. The SVG embeds the font, but LibreOffice uses Virgil only when
it is installed as a system font. The font file's family name is `Virgil 3 YOFF`, so fontconfig also needs an alias.
For example, in `/etc/fonts/local.conf`:

```xml
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <alias binding="same">
    <family>Virgil</family>
    <prefer><family>Virgil 3 YOFF</family></prefer>
  </alias>
</fontconfig>
```

With the alias in place, `fc-match Virgil` names the Virgil font file.

## Rendering without Sphinx

`render()` draws one diagram through a cache directory of your choice. Importing it loads neither Sphinx nor docutils.

```python
from pathlib import Path

from sphinxext.kroki.render import render

path = render(
    "mermaid",
    "svg",
    "graph TD; A-->B",
    server="https://kroki.io",
    cache_dir=Path("_kroki"),
    timeout=30,
)
print(path)
```

It returns the image's path and calls the server only on a cache miss. The format is `svg`, `png`, `pdf` or `jpeg`;
any other raises `ValueError`. `RenderError`, from the same module, means that the server could not be reached or
answered anything but the image. Its subclass `CacheWriteError` means that the cache could not keep the image.
`render()` sends a `User-Agent` of its own, because kroki.io refuses Python's default one.

## Privacy

The default server, the public `https://kroki.io`, receives every diagram source in your docs. A diagram source is
sent once per format, whenever the cache does not hold its image. For diagram sources you would not publish, run your
own Kroki server, for example with Docker:

```bash
docker run -d -p 8000:8000 yuzutech/kroki
```

Then point the extension at it in `conf.py`:

```python
kroki_url = "http://localhost:8000"
```

For one build, `sphinx-build -D kroki_url=http://localhost:8000` sets it instead. The `yuzutech/kroki` container draws
PlantUML, Graphviz and many other types itself. Mermaid, BPMN and Excalidraw need companion containers, which Kroki's
[install guide](https://docs.kroki.io/kroki/setup/install/) describes.

The Kroki server also writes the content of each diagram image. Scripts in an SVG do not run inside a page. But a
reader who opens the SVG itself runs them in your docs' origin. Sphinx links a sized image to its file, and
`:class: no-scaled-link` removes that link. A reader can still open the image in a tab, though. So point `kroki_url`
only at a server you trust. Or serve `_images/` with the header `Content-Security-Policy: script-src 'none'`. Scope
that header to `_images/`, because site-wide it would also block Sphinx's search.

## Why not sphinxcontrib-kroki?

[sphinxcontrib-kroki](https://pypi.org/project/sphinxcontrib-kroki/) does the same job. Its last release, 1.3.0, is
from November 2021. It writes each download straight into its cache, so a cut-off download stays cached. Its request
has no timeout. A diagram with a mistake, such as a missing file, becomes a warning, and the page builds without it.
The image loses `:class:`, and its alt text is the whole diagram source. The package imports `pkg_resources`, which
setuptools has not shipped since 82.0.0. Each diagram gets one format, set by `kroki_output_format` or `:format:`, not
by the builder. The 2026 fork [sphinx-kroki](https://pypi.org/project/sphinx-kroki/) fixes the cache, the timeout,
`:class:` and the import. Its alt text is still the diagram source, and the builder still does not choose the format.

Both have features that this extension lacks. They take `:format:` and `kroki_output_format`, Kroki's diagram options
as YAML in `:options:`, and the diagram type from a file's extension. They also declare support for older versions:
Python 3.6 or later for 1.3.0, Python 3.9 or later for the fork, and no minimum Sphinx. This extension needs Python
3.13 and Sphinx 9.2.

## Development

Run the tests from the repository root, with Sphinx and the `dev` dependency group of `pyproject.toml` installed:

```bash
PYTHONPATH=src python -m pytest -q tests
```

They use a local stand-in for the Kroki server and need no network. They also build this README's examples and check
its tables and requirements against the code. Each image's name ends with the first 12 hex digits of the SHA-256 of
its diagram source, and the tests check that too. With `KROKI_LIVE_TESTS=1`, more tests run against kroki.io itself.
One of them checks that each image is, byte for byte, what kroki.io draws from its diagram source. Lint with
`ruff check .` and `ruff format --check .`.

## Requirements

- Python 3.13 or later
- Sphinx 9.2 or later, below 10
- myst-parser for MyST pages; the tests use 5.2.0
- network access to the Kroki server while the docs build

## Licence

MIT. See [LICENSE](https://github.com/InqiML/sphinxext-kroki/blob/main/LICENSE).
