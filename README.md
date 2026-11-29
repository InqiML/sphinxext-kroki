# sphinxext-kroki

A Sphinx extension that draws diagrams through a [Kroki](https://kroki.io) server: Mermaid, PlantUML, Excalidraw,
Graphviz and every other diagram type of Kroki v0.37.1. Each builder gets an output format it accepts. One
`singlehtml` build can serve both a browser and pandoc. A diagram that cannot be drawn stops the build.

## Install

The package is not published to an index. Install it into the docs environment from a checkout of this repository, or
from a wheel built from one:

```bash
pip install <path to the checkout>
pip install <path to the wheel>
```

Then add it to `conf.py`. A project with MyST pages needs myst-parser too:

```python
extensions = ["myst_parser", "sphinxext.kroki"]
```

## Example

```{kroki} mermaid
:alt: A flow from A to B.

graph TD; A-->B
```

## Docs

- [Glossary](docs/glossary.md)
- [Writing diagrams](docs/diagrams/usage/writing-diagrams.md)
- [Exporting to office formats](docs/diagrams/usage/exporting-to-office-formats.md)
- [Rendering without Sphinx](docs/diagrams/usage/rendering-without-sphinx.md)
- [Rendering pipeline](docs/diagrams/design/rendering-pipeline.md)
- [Configuration values](docs/diagrams/reference/configuration-values.md)
- [Directive options](docs/diagrams/reference/directive-options.md)
- [Kroki output formats](docs/diagrams/reference/kroki-output-formats.md)
- [Python API](docs/diagrams/reference/python-api.md)
- [Running the tests](docs/diagrams/testing/running-the-tests.md)

## Requirements

Python 3.13 or later, Sphinx 9.2, and network access to the Kroki server while the docs build. The default server is
the public `https://kroki.io`, which receives every diagram source.

## Licence

MIT. See [LICENSE](LICENSE).
