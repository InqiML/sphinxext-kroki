# Rendering pipeline

## When rendering happens

In the {term}`read phase`, the directive checks the diagram and leaves a `diagram` node in the doctree. In the
{term}`write phase`, a `doctree-resolved` handler renders each diagram for the current builder. It replaces the node
with an ordinary image node and registers the file with Sphinx, which then copies it like any image. Rendering waits
for the write phase because Sphinx reuses a cached doctree for later builders.

## How the output format is chosen

The {term}`primary format` is the first of the builder's {term}`accepted image types` that Kroki offers for the
diagram type. Sphinx picks among an image's candidates in the same order. A builder that accepts none of the type's
output formats stops the build.

## The fallback format

In an {term}`HTML builder`, a diagram type with a {term}`fallback format` is written as a `<picture>`:

```html
<picture><source srcset="_images/<cache key>.svg" type="image/svg+xml" /><img alt="…" class="no-scaled-link" src="_images/<cache key>.png" />
</picture>
```

The `<img>` carries `no-scaled-link`. Otherwise Sphinx would wrap a sized image in a link, and an `<img>` inside an
`<a>` is no longer the `<picture>`'s child. The `<source>` is self-closed, because EPUB pages are XHTML.

## How the cache stays correct

The {term}`cache key` is the SHA-256 of the server's address, the diagram type, the output format and the diagram
source. Each download goes to a temporary file of its own. The file is synced and then renamed onto its final name.
So a file under its final name is always complete, and two builds that render the same diagram cannot corrupt it.

## The request

`render()` sends the diagram source as a `POST` body, with a `User-Agent` of its own. kroki.io refuses Python's
default user agent. Redirects are not followed, because urllib would turn the `POST` into a `GET`. The timeout of 30
seconds bounds the connection and each wait for data. It bounds neither the whole transfer nor the DNS lookup.

## Trust in the Kroki server

The {term}`Kroki server` chooses every file in `_images/`. Scripts in an SVG do not run when a page shows it
through `<img>` or `<source>`. But Sphinx links an image that has a `:width:` or a `:height:` to its file, and a
reader can open any image in a tab. The browser then loads the SVG as a document in the docs' origin, and a script
in it runs there. A diagram with `:class: no-scaled-link` keeps Sphinx from linking its image to the file. A reader
can still open the image in a tab. So serve the files under `_images/` with a `Content-Security-Policy` header, such
as `script-src 'none'`, or serve the docs from an origin that holds no credentials. Scope the header to those files.
A site-wide `script-src 'none'` would also block the scripts of Sphinx's own search. Point `kroki_url` only at a
server that you trust.

## What fails, and how

Every {term}`usage error` and every {term}`render failure` raises `DiagramError`, with the page and line. The build
then stops with status 2, with or without `-W`. A warning would not be enough. Under `-W`, a failed build leaves
Sphinx's cached environment valid, and the next build would pass without the diagram. An exception makes Sphinx
discard that environment.

The directive checks its argument and options itself. docutils and MyST would otherwise report them their own ways
and drop the diagram or the option. One case never reaches the directive: an options block that docutils cannot
parse. A transform turns docutils' error for it into a `DiagramError`. It runs before Sphinx's smart quotes, which
would rewrite the error's quotes in the project's language.

A message from the read phase is one line, because a parallel read passes on only the first line of an exception. A
render failure's first line names the page, line, server, diagram type and output format. Kroki's answer follows on
the next lines.
