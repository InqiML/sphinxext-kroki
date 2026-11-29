Two diagrams
============

.. kroki:: mermaid
   :alt: A request goes from the browser to the server and back.
   :caption: One request.

   sequenceDiagram
     Browser->>Server: GET /
     Server-->>Browser: 200 OK

.. kroki:: excalidraw
   :file: architecture.excalidraw
   :alt: A box labelled Browser, drawn by hand.
   :width: 80%
