# Exporting to office formats

## One build for the site and for pandoc

The {term}`office export` reads the `singlehtml` output with pandoc. Set a {term}`fallback format` for Mermaid in
`conf.py`, as the example project does:

```{literalinclude} ../../examples/myst/conf.py
:language: python
```

Each Mermaid diagram is then written as a `<picture>`. A browser shows its SVG `<source>`. pandoc reads only the
PNG `<img>`. So one `singlehtml` build serves the site and the office export.

## Why Mermaid needs a PNG and PlantUML does not

Mermaid's SVG draws its labels as HTML inside `foreignObject`, and styles its shapes with CSS. LibreOffice draws
neither. PlantUML's SVG works in LibreOffice and stays vector, so it needs no fallback. Kroki offers only SVG for
Excalidraw, D2 and BPMN, so they cannot have one.

## Excalidraw's hand font

LibreOffice draws Excalidraw's labels in its hand font only when Virgil is installed as a system font. The font
file's family name is `Virgil 3 YOFF`, so fontconfig also needs an alias from `Virgil` to that name. This alias, in
`/etc/fonts/local.conf`, maps one name to the other:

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
