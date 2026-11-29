# Running the tests

## The fake Kroki server

The tests start a local stand-in for a {term}`Kroki server`. By default it answers each request with a short body.
The body starts with the output format's signature and ends with the request path, so two diagrams never share a
file. A test can script any other answer: an error status, a wrong content type, a cut-off body or a slow answer.
The server records every request, so a test can check what `render()` sent.

## Commands

From the repository root, in an environment with Sphinx 9.2, myst-parser 5 and pytest:

```bash
PYTHONPATH=src python -m pytest -q tests
```

They need no network. Lint with `ruff check .` and `ruff format --check .`.

## Live tests

With `KROKI_LIVE_TESTS=1`, more tests run against `https://kroki.io` itself. They render Mermaid as SVG and PNG,
PlantUML as PDF and Excalidraw as SVG, and check each file's content type and first bytes. They render the
documented Excalidraw example and look for its label in the SVG. They also check the answers that
{doc}`../reference/kroki-output-formats` lists, the 403 for Python's default user agent, and the redirect for plain
`http`.

## Building the docs

The `-W` build checks the glossary terms and the references. It needs the `docs` dependency group of `pyproject.toml`:

```bash
python -m sphinx -W --keep-going -b html docs docs/_build/html
```
