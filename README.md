# sphinxext-kroki

A Sphinx extension that turns diagrams written as text into images. You write a Mermaid, PlantUML, Graphviz or
Excalidraw diagram, or any of the other types listed below, straight into a page in MyST Markdown or reStructuredText.
When you build your docs, a [Kroki](https://kroki.io) server draws each diagram, and the image appears in its place.

Each builder gets a format it can show: SVG for HTML, PDF or PNG for LaTeX, and a PNG for pandoc if you ask for one.
The images are cached, so Kroki only draws the diagrams that aren't in the cache yet, and changing a diagram always
draws it again. If a diagram can't be drawn, the build stops and tells you the page and line.

Here are two examples. Each image is what kroki.io draws from the diagram source above it.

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

Kroki draws Mermaid diagrams on a transparent background, so dark arrows would disappear on a dark page. The
`%%{init}%%` line at the top makes them grey.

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

## Getting started

Install the package with pip:

```bash
pip install sphinxext-kroki
```

Then add it to `extensions` in your `conf.py`. If you write pages in MyST Markdown, you also need
[myst-parser](https://pypi.org/project/myst-parser/):

```python
extensions = ["myst_parser", "sphinxext.kroki"]
```

A diagram is a `kroki` directive with the diagram type as its argument. Every diagram needs `:alt:` text or a
`:caption:`. After the options, leave a blank line and write the diagram source. In MyST Markdown, it looks like this:

````markdown
```{kroki} graphviz
:alt: Node a points to node b.

digraph { a -> b }
```
````

And in reStructuredText:

```rst
.. kroki:: graphviz
   :alt: Node a points to node b.

   digraph { a -> b }
```

Both draw this:

![Node a points to node b.](https://raw.githubusercontent.com/InqiML/sphinxext-kroki/main/images/quick-start-0e2fa974fba5.svg)

Then build your docs as usual, for example with `sphinx-build -M html docs docs/_build`. The build needs to reach the
Kroki server for every diagram that isn't in the cache yet.

## Writing diagrams

The diagram type can be any of Kroki's, such as `mermaid`, `plantuml`, `graphviz` or `excalidraw`. If the extension
doesn't know the type, the build stops and lists the types it does know.

You can write the diagram source inside the directive, as above, or keep it in its own file and point to it with
`:file:`. A directive can't have both. Like `literalinclude`, the path can use `..` and symbolic links, so the file can
live outside your source directory. When the file changes, Sphinx reads the page again and the diagram is drawn again.

The directive takes these options:

| Option | Value | Effect |
|---|---|---|
| `:file:` | a path, relative to the page, or to the source directory with a leading `/` | reads the diagram source from this file |
| `:alt:` | text | sets the image's alt text |
| `:caption:` | one line of inline markup | puts the image in a figure with this caption |
| `:width:` | a length, a percentage or a unitless number | sets the image's width |
| `:height:` | a length or a unitless number | sets the image's height |
| `:align:` | `left`, `center` or `right` | aligns the figure, or the image when there is no caption |
| `:class:` | class names | adds these classes to the image |

If you leave out `:alt:`, the caption's text becomes the alt text. To link to a diagram, put a label in front of it:
`(flow)=` in MyST, or `.. _flow:` in reST. With a caption and `numfig = True`, `{numref}` and `:numref:` link to the
diagram by its figure number.

## When a diagram can't be drawn

A mistake in a directive stops the build and names the page and line, whether or not you build with `-W`. The same
happens when the Kroki server can't draw a diagram, and the server's explanation follows on the next lines of the
message. The error is `sphinxext.kroki.errors.DiagramError`, and `sphinx-build` exits with status 2.

A warning wouldn't be enough here. Under `-W`, Sphinx would keep its cached environment, and the next build would pass
without the diagram. Parallel builds with `-j` work too.

## Configuration

You can set these in `conf.py`:

| Setting | Default | Meaning |
|---|---|---|
| `kroki_url` | `"https://kroki.io"` | the Kroki server's address: `http` or `https`, a host, and an optional path prefix |
| `kroki_cache_dir` | `None` | the directory for the cached images, as a string or a `Path`; a relative path starts at the directory of `conf.py` |
| `kroki_html_fallback_formats` | `{}` | a fallback format for HTML builders, per diagram type, such as `{"mermaid": "png"}` |

The build refuses a `kroki_url` without an `http` or `https` scheme and a host. Each connection attempt and each read
waits at most 30 seconds. There's no limit on the DNS lookup or on the request as a whole, and the timeout isn't a
setting.

## The cache

By default, the extension keeps its images in a `kroki` directory inside Sphinx's doctree directory. With
`sphinx-build -M`, which is how `make` runs it, that is `<build directory>/doctrees/kroki`. With `-b`, it is
`<output directory>/.doctrees/kroki`.

Each file's name is a hash of the server's address, the diagram type, the format and the diagram source. A later build
reuses the file without asking the server, and so does any other builder that needs the same format. Nothing ever
removes old files from the cache, and you can always delete it safely. Delete it when you want every diagram drawn
again, for example after the Kroki server has been upgraded.

## Building offline

If you'd rather keep the images with your docs, set `kroki_cache_dir`:

```python
kroki_cache_dir = "diagrams"
```

A relative path starts at the directory that holds `conf.py`. Build once while the Kroki server is reachable, then
commit the directory. Later builds find every image there and don't contact the server at all. That's handy for a CI
job, or for tests that run without a network.

Each format is a separate file, so build with every builder you'll need offline, such as `html` and `latex`, before
you commit. The server's address is part of each file's hash, so a committed cache only works with the same
`kroki_url`. If you change the address, the build asks the server again. A diagram that's missing from the directory
is still fetched and saved there, and if the server can't be reached, the build stops as usual.

## Output formats

Every Sphinx builder has a list of image formats it accepts, in order of preference. A diagram gets the first format
on that list that Kroki can draw for its type. For three common types, that works out like this:

| Builder | Mermaid | PlantUML | Excalidraw |
|---|---|---|---|
| `html`, `dirhtml`, `singlehtml`, `epub` | SVG | SVG | SVG |
| `latex` | PNG | PDF | error |
| `texinfo` | PNG | PNG | error |
| `text`, `man`, `gettext`, `linkcheck` | source | source | source |

"error" means the build stops at that diagram. "source" means the builder shows the diagram source as a code block,
and no Kroki server is called. Third-party builders that don't support images, such as sphinx-markdown-builder's
`markdown`, do the same.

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

So LaTeX and Texinfo builds can't show a type that Kroki only draws as SVG.

## Exporting to DOCX, ODT or PDF

pandoc can turn a `singlehtml` build into DOCX or ODT, and LibreOffice can turn those into PDF. pandoc takes each image
from its `<img>` element, which is a problem for Mermaid. Mermaid's SVG draws its labels as HTML inside
`foreignObject` and styles its shapes with CSS, and LibreOffice draws neither. So give Mermaid a PNG fallback in
`conf.py`:

```python
kroki_html_fallback_formats = {"mermaid": "png"}
```

HTML builders then write each Mermaid diagram as a `<picture>`. A browser shows the SVG, and pandoc takes the PNG, so
one `singlehtml` build works for both the site and the export. PlantUML's SVG works in LibreOffice as it is. A
fallback must be `png` or `jpeg`, and Kroki must offer it for the diagram type. So a type that Kroki only draws as
SVG, such as Excalidraw, can't have one.

Excalidraw draws its labels in its own hand-drawn font, Virgil. The SVG embeds the font, but LibreOffice only uses
Virgil when it's installed as a system font. The font file's family name is `Virgil 3 YOFF`, so fontconfig also needs
an alias, for example in `/etc/fonts/local.conf`:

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

With the alias in place, `fc-match Virgil` finds the Virgil font file.

## Using it without Sphinx

`render()` draws a single diagram into a cache directory you choose. Importing it loads neither Sphinx nor docutils.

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

It returns the image's path, and only calls the server when the image isn't in the cache. The format is `svg`, `png`,
`pdf` or `jpeg`, and anything else raises `ValueError`. A `RenderError`, from the same module, means the server
couldn't be reached or answered with something other than the image. Its subclass `CacheWriteError` means the image
couldn't be saved in the cache. `render()` sends its own `User-Agent`, because kroki.io refuses Python's default one.

## Privacy and security

The default server, the public `https://kroki.io`, receives the source of every diagram in your docs. Each diagram
source is sent once per format, whenever its image isn't in the cache. If your diagrams hold anything you wouldn't
publish, run your own Kroki server, for example with Docker:

```bash
docker run -d -p 8000:8000 yuzutech/kroki
```

Then point the extension at it in `conf.py`:

```python
kroki_url = "http://localhost:8000"
```

For a single build, you can pass `-D kroki_url=http://localhost:8000` to `sphinx-build` instead. The `yuzutech/kroki`
container draws PlantUML, Graphviz and many other types on its own. Mermaid, BPMN and Excalidraw need companion
containers, which Kroki's [install guide](https://docs.kroki.io/kroki/setup/install/) describes.

The Kroki server also controls what's inside each image. Scripts in an SVG don't run when the SVG is shown in a page.
But a reader who opens the SVG file itself runs them in your docs' origin. Sphinx links a sized image to its file, and
`:class: no-scaled-link` removes that link, but a reader can still open the image in a new tab. So only point
`kroki_url` at a server you trust, or serve `_images/` with the header `Content-Security-Policy: script-src 'none'`.
Keep that header to `_images/`, because on the whole site it would also block Sphinx's search.

## Why not sphinxcontrib-kroki?

[sphinxcontrib-kroki](https://pypi.org/project/sphinxcontrib-kroki/) does the same job, but its last release, 1.3.0,
came out in November 2021. It writes each download straight into its cache, so a download that gets cut off stays
cached. Its requests have no timeout. A mistake in a diagram, such as a missing file, only becomes a warning, and the
page builds without the diagram. The image loses its `:class:`, and its alt text is the whole diagram source. The
package imports `pkg_resources`, which setuptools hasn't shipped since 82.0.0. And each diagram gets one format, set
by `kroki_output_format` or `:format:`, not by the builder.

The 2026 fork [sphinx-kroki](https://pypi.org/project/sphinx-kroki/) fixes the cache, the timeout, `:class:` and the
import. Its alt text is still the diagram source, though, and the builder still doesn't choose the format.

Both have features that this extension doesn't. They take a format in `:format:` or `kroki_output_format`, Kroki's
diagram options as YAML in `:options:`, and the diagram type from a file's extension. They also declare support for
older versions: Python 3.6 or later for 1.3.0, Python 3.9 or later for the fork, and no minimum Sphinx. This
extension needs Python 3.13 and Sphinx 9.2.

## Development

Run the tests from the repository root, with Sphinx and the `dev` dependency group from `pyproject.toml` installed:

```bash
PYTHONPATH=src python -m pytest -q tests
```

The tests use a fake Kroki server that runs locally, so they don't need a network. They also build this README's
examples and check its tables and requirements against the code. Each image's file name ends with the first 12 hex
digits of the SHA-256 of its diagram source, and the tests check that too. With `KROKI_LIVE_TESTS=1`, more tests run
against kroki.io itself. One of them checks that each image in this README is, byte for byte, what kroki.io draws from
its diagram source. To lint, run `ruff check .` and `ruff format --check .`.

## Requirements

- Python 3.13 or later
- Sphinx 9.2 or later, below 10
- myst-parser for MyST pages; the tests use 5.2.0
- network access to the Kroki server, for diagrams that aren't in the cache yet

## Licence

MIT. See [LICENSE](https://github.com/InqiML/sphinxext-kroki/blob/main/LICENSE).
