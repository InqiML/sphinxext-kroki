"""Render one Mermaid diagram to SVG through Kroki, without Sphinx."""

from pathlib import Path

from sphinxext.kroki.render import render


def main(server: str = "https://kroki.io", cache_dir: str = "_kroki") -> Path:
    path = render(
        "mermaid", "svg", "graph TD; A-->B", server=server, cache_dir=Path(cache_dir), timeout=30
    )
    print(path)
    return path


if __name__ == "__main__":
    main()
