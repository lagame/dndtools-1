# Original item image import contract

`Item.image_original` stores an unmodified book image. It is separate from
`Item.image`, which is reserved for improved or commissioned art. The item page
shows the original scan and its book, printed page and credit. A scan may retain
the page's paper/background color; the UI does not claim that the background is
transparent.

## Manifest

The importer accepts UTF-8 JSON with schema `dndtools.item-art.v1`:

```json
{
  "schema": "dndtools.item-art.v1",
  "entries": [{
    "item_id": 123,
    "expected_name": "Longsword",
    "expected_rulebook_id": 1,
    "image_file": "images/longsword.png",
    "sha256": "<64 lowercase hex characters>",
    "source_book": "Player's Handbook",
    "source_page": 116,
    "source_pdf_page": 118,
    "source_credit": "Credit as printed in the source",
    "source_pdf_sha256": "<64 lowercase hex characters>",
    "notes": "Optional editorial note"
  }]
}
```

`image_file` is relative to the manifest directory and must stay beneath it.
Only JPG/JPEG and PNG are accepted. The importer verifies each image SHA-256,
item ID, exact name, rulebook ID and source PDF hash syntax. It requires source
book and credit. `source_page` is the printed page shown to readers;
`source_pdf_page` identifies the PDF page used during extraction. Notes stay in
the import record and are not presented as rule text.

The `source_pdf_sha256` is carried into the receipt and checked for valid SHA-256
syntax. The importer cannot validate a source PDF it was not given; the curator
must calculate and check that hash against the reviewed PDF before approving the
manifest. Pixel-level fidelity to the PDF crop is likewise a review responsibility.

## Running

Dry-run (default):

```sh
python manage.py import_item_original_art path/to/import-manifest.json
```

Commit, always writing a new receipt path:

```sh
python manage.py import_item_original_art path/to/import-manifest.json \
  --commit --receipt path/to/item-art-receipt.json
```

The command validates the full manifest before writing. It only fills empty
original image and provenance fields, refuses identity mismatches and existing
images/provenance, and refuses to overwrite destination files or receipts. The
receipt contains the manifest hash and each imported image/source hash. Source
files are not modified; imported files are copied to `MEDIA_ROOT/item_original/`.
No text, translations, prices, rules, requirements or relationships are updated.

The command receipt is an import audit record, not a database backup or editorial
approval. Take and verify the normal database backup before a production import;
review all public item content and the exact image manifest separately.
