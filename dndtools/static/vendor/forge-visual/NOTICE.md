# Forge Visual local codecs

These browser assets came from the user's `Forja-Visual-Codex.zip`.
No CDN or remote encoding service is used at runtime.

* gifenc 1.0.3: MIT, by Matt DesLauriers. Original license is in
  `licenses/gifenc-LICENSE.md`. Both original distribution files are preserved.
* h264-mp4-encoder 1.0.12: MIT, by Trevor Sundberg. Original license is in
  `licenses/h264-mp4-encoder-LICENSE.md`. Exact upstream source:
  https://github.com/TrevorSundberg/h264-mp4-encoder/tree/6d177fd043157606224cef4702e134dd31f6adfa
* Its bundled minih264 uses the public-domain license supplied as
  `licenses/minih264-LICENSE.txt`. Exact source:
  https://github.com/TrevorSundberg/minih264/tree/25f441086ac8f2eef1c883476c095f9397843ac8
* Its bundled libmp4v2 is MPL 1.1; the complete license is supplied as
  `licenses/libmp4v2-MPL-1.1.txt`. Source for this binary's upstream submodule,
  including the author's Emscripten changes, is available at:
  https://github.com/TrevorSundberg/libmp4v2/tree/d49b4466ed76fc23b59e31a5f7f10f34b30ad7c4

The unmodified H.264 bundle is retained alongside `-csp.js`. The latter changes
only three Emscripten JavaScript binding wrappers to lexical closures, avoiding
dynamic JavaScript generation during encoding. The compiled codec/WASM is not
modified. Reversible before/after fragments and SHA-256 are recorded in
`_artefatos-agentes/forja-visual-a/h264-csp-adaptation.json`. The adapted JavaScript
is distributed in source form; changes are by the D&D Tools project, 2026-12-28.

Animated WebP muxing is implemented locally from the public RIFF/ANIM/ANMF format
specification: https://developers.google.com/speed/webp/docs/riff_container .
Individual frames use the browser's WebP encoder.

The artwork is separate from these software licenses. `items.webp` is preserved
byte-for-byte from the user-supplied archive; no third-party attribution or art
license is invented. Additional artwork provenance is recorded separately.
