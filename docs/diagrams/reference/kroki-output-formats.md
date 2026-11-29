# Kroki output formats

## Output formats per diagram type

Kroki v0.37.1 offers these output formats.

| Diagram types | svg | png | pdf | jpeg |
|---|---|---|---|---|
| `actdiag`, `blockdiag`, `nwdiag`, `packetdiag`, `rackdiag`, `seqdiag` | yes | yes | yes | |
| `bpmn`, `bytefield`, `d2`, `dbml`, `excalidraw`, `goat`, `lini`, `nomnoml`, `pikchr`, `svgbob`, `wavedrom` | yes | | | |
| `c4plantuml`, `plantuml`, `structurizr` | yes | yes | yes | |
| `diagramsnet`, `ditaa`, `mermaid`, `symbolator`, `wireviz` | yes | yes | | |
| `dot`, `erd`, `graphviz`, `tikz` | yes | yes | yes | yes |
| `umlet` | yes | yes | | yes |
| `vega`, `vegalite` | yes | yes | yes | |

## Output formats per builder

| Builder | Accepted image types, in order | mermaid | plantuml | excalidraw |
|---|---|---|---|---|
| `html`, `dirhtml`, `singlehtml`, `epub` | `image/svg+xml`, `image/png`, `image/gif`, `image/jpeg` | svg | svg | svg |
| `latex` | `application/pdf`, `image/png`, `image/jpeg` | png | pdf | render failure |
| `texinfo` | `image/png`, `image/jpeg`, `image/gif` | png | png | render failure |
| `text`, `man`, `gettext`, `linkcheck`, `markdown`, `llms-markdown` | none | literal block | literal block | literal block |

## Kroki's answers

kroki.io gives these answers. A self-hosted server may differ in its headers.

| Request | Status | Content type | Body |
|---|---|---|---|
| a valid diagram, each of `svg`, `png`, `pdf` | 200 | the format's MIME type | the file |
| a valid diagram, `jpeg` | 200 | `image/jpeg`, with `Content-Length` | the file |
| a Mermaid syntax error | 400 | `text/plain`, with `Content-Length` | `Error 400: SyntaxError: Parse error on line 2: …`, then a JavaScript stack trace |
| a PlantUML syntax error | 400 | `text/plain`, with `Content-Length` | `Error 400: Syntax Error? (Assumed diagram type: sequence) (line: 2)` |
| an output format the type lacks | 400 | `text/plain`, with `Content-Length` | `Error 400: Unsupported output format: png for excalidraw. Must be one of svg.` |
| an unknown diagram type | 404 | `text/plain`, with `Content-Length` | `Error 404: Not Found` |
