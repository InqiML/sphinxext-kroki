# Directive options

## Options

| Option | Value | Goes to |
|---|---|---|
| `:file:` | a path, relative to the page or, with a leading `/`, to the source directory | the diagram source |
| `:alt:` | text | the image's alt text |
| `:caption:` | one line of inline markup | a `figure` with this caption around the image |
| `:width:` | a length, a percentage or a unitless number | the image |
| `:height:` | a length or a unitless number | the image |
| `:align:` | `left`, `center` or `right` | the figure when there is a caption, else the image |
| `:class:` | class names | the image |

The {term}`image options` are `:alt:`, `:width:`, `:height:`, `:align:` and `:class:`. They mean what they mean on
docutils' `image` and `figure` directives.

The alt text is `:alt:`. Without it, the alt text is the caption's plain text.

## Usage errors

Each usage error stops the build with the page and line.

| Condition | Message |
|---|---|
| no argument | `The kroki directive needs a diagram type, such as mermaid.` |
| an argument of more than one word | `The diagram type must be one word. If the diagram source follows the directive line, leave a blank line before it.` |
| an argument that is not in the format table | `Unknown diagram type "mermiad". Known types: actdiag, blockdiag, …` |
| an option the directive does not have | `Unknown option :wdth:. Options: :align:, :alt:, :caption:, …` |
| an option without a value | `The :alt: option needs a value.` |
| an option value that docutils' converter rejects | `Invalid :width: "50 furlongs": <the converter's reason>` |
| content and `:file:` both given | `Give the diagram source as content or with :file:, not both.` |
| neither given | `The kroki directive needs a diagram source: content or :file:.` |
| the file cannot be read, or is not UTF-8 | `Cannot read diagram file images/x.excalidraw: <reason>` |
| the diagram source is empty or only whitespace | `The diagram source is empty.` |
| neither `:alt:` nor `:caption:` | `A diagram needs :alt: or :caption:. If you gave one, check the options block's syntax.` |
