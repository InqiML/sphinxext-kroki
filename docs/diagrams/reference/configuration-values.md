# Configuration values

| Setting | Default | Rebuild | Meaning |
|---|---|---|---|
| `kroki_url` | `"https://kroki.io"` | `env` | the Kroki server's address, `http` or `https`, with an optional path prefix |
| `kroki_html_fallback_formats` | `{}` | `html` | maps a diagram type to its fallback format in HTML builders, such as `{"mermaid": "png"}` |

The timeout is not a setting. Every Kroki call that a build makes waits at most 30 seconds for the connection and
for each read.

## Values the build refuses

The build stops with a `ConfigError` for:
- an address without an `http` or `https` scheme and a host;
- a fallback entry whose diagram type is not in the {term}`format table`;
- a fallback format other than `png` or `jpeg`;
- a fallback format that Kroki does not offer for that diagram type.

SVG is never a fallback format, because it is always the primary format in HTML builders.
