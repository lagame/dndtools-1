"""Safely import source scans for catalog Items from a hashed JSON manifest."""
import hashlib
import json
import os
import shutil
from pathlib import Path, PurePosixPath

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dnd.models import Item


SCHEMA = 'dndtools.item-art.v1'
HEX = set('0123456789abcdef')


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


class Command(BaseCommand):
    help = 'Dry-run or import original item images from a hash-checked manifest.'

    def add_arguments(self, parser):
        parser.add_argument('manifest', type=Path)
        parser.add_argument('--commit', action='store_true', help='Write only image and provenance fields.')
        parser.add_argument('--receipt', type=Path, help='New path for the immutable import receipt; required with --commit.')

    def handle(self, *args, **options):
        manifest_path = options['manifest'].resolve()
        try:
            raw = manifest_path.read_bytes()
            manifest = json.loads(raw.decode('utf-8'))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise CommandError('Cannot read manifest: %s' % exc)
        if manifest.get('schema') != SCHEMA or not isinstance(manifest.get('entries'), list):
            raise CommandError('Unsupported item-art manifest schema.')

        plans, seen = [], set()
        for entry in manifest['entries']:
            required = ('item_id', 'expected_name', 'expected_rulebook_id', 'image_file', 'sha256',
                        'source_book', 'source_page', 'source_pdf_page', 'source_credit', 'source_pdf_sha256')
            if any(key not in entry for key in required):
                raise CommandError('Manifest entry is missing required provenance or identity fields.')
            item_id = entry['item_id']
            if not isinstance(item_id, int) or item_id in seen:
                raise CommandError('Item IDs must be unique integers: %r' % item_id)
            if (not isinstance(entry['expected_rulebook_id'], int) or
                    not isinstance(entry['source_page'], int) or entry['source_page'] < 1 or
                    not isinstance(entry['source_pdf_page'], int) or entry['source_pdf_page'] < 1):
                raise CommandError('Rulebook ID and printed/PDF pages must be positive integers for item %s.' % item_id)
            seen.add(item_id)
            rel = PurePosixPath(entry['image_file'])
            if rel.is_absolute() or '..' in rel.parts or not rel.parts or rel.suffix.lower() not in ('.jpg', '.jpeg', '.png'):
                raise CommandError('Unsafe or unsupported image_file for item %s.' % item_id)
            image_path = (manifest_path.parent / Path(*rel.parts)).resolve()
            if manifest_path.parent.resolve() not in image_path.parents or not image_path.is_file():
                raise CommandError('Image file is missing or outside manifest directory for item %s.' % item_id)
            image_hash = entry['sha256']
            pdf_hash = entry['source_pdf_sha256']
            if not self._valid_hash(image_hash) or sha256_file(image_path) != image_hash.lower():
                raise CommandError('Image hash mismatch for item %s.' % item_id)
            if not self._valid_hash(pdf_hash):
                raise CommandError('Invalid source PDF hash for item %s.' % item_id)
            if not all(str(entry[key]).strip() for key in ('expected_name', 'source_book', 'source_credit')):
                raise CommandError('Name, source book and credit are required for item %s.' % item_id)
            item = Item.objects.filter(pk=item_id).first()
            if not item:
                raise CommandError('Item %s does not exist.' % item_id)
            if item.name != entry['expected_name'] or item.rulebook_id != entry['expected_rulebook_id']:
                raise CommandError('Item identity mismatch for ID %s; no changes made.' % item_id)
            if item.image_original:
                raise CommandError('Item %s already has an original image; refusing to replace it.' % item_id)
            if any((item.original_image_source, item.original_image_source_page, item.original_image_credit)):
                raise CommandError('Item %s already has image provenance; refusing to replace it.' % item_id)
            plans.append((item, entry, image_path, image_hash.lower()))

        self.stdout.write('Manifest SHA-256: %s' % hashlib.sha256(raw).hexdigest())
        for item, entry, _path, digest in plans:
            self.stdout.write('Item %d %s: %s p. %s, image %s' % (
                item.pk, item.name, entry['source_book'], entry['source_page'], digest))
        self.stdout.write('Validated %d original image(s); no item rules or translations selected.' % len(plans))
        if not options['commit']:
            self.stdout.write('Dry run only. Pass --commit --receipt <new-file> to import.')
            return
        receipt_path = options.get('receipt')
        if not receipt_path:
            raise CommandError('--receipt is required with --commit.')
        receipt_path = receipt_path.resolve()
        if receipt_path.exists():
            raise CommandError('Receipt path already exists; refusing to overwrite it.')

        media_root = Path(settings.MEDIA_ROOT).resolve()
        created_files = []
        receipt = {
            'schema': SCHEMA, 'manifest_sha256': hashlib.sha256(raw).hexdigest(),
            'items': [], 'mode': 'commit',
        }
        receipt_created = False
        try:
            receipt_path.parent.mkdir(parents=True, exist_ok=True)
            with transaction.atomic():
                for item, entry, image_path, digest in plans:
                    suffix = image_path.suffix.lower()
                    relative = Path('item_original') / ('%d%s' % (item.pk, suffix))
                    destination = media_root / relative
                    if destination.exists():
                        raise CommandError('Destination exists for item %d; refusing to overwrite.' % item.pk)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(image_path, destination)
                    created_files.append(destination)
                    if sha256_file(destination) != digest:
                        raise CommandError('Copied image hash mismatch for item %d.' % item.pk)
                    item.image_original.name = relative.as_posix()
                    item.original_image_source = entry['source_book']
                    item.original_image_source_page = str(entry['source_page'])
                    item.original_image_credit = entry['source_credit']
                    item.save(update_fields=('image_original', 'original_image_source',
                                             'original_image_source_page', 'original_image_credit'))
                    receipt['items'].append({
                        'item_id': item.pk, 'name': item.name, 'rulebook_id': item.rulebook_id,
                        'image_file': relative.as_posix(), 'image_sha256': digest,
                        'source_book': entry['source_book'], 'source_page': entry['source_page'],
                        'source_pdf_page': entry['source_pdf_page'],
                        'source_pdf_sha256': entry['source_pdf_sha256'],
                        'source_credit': entry['source_credit'],
                        'notes': entry.get('notes', ''),
                    })
                with open(receipt_path, 'x', encoding='utf-8') as stream:
                    receipt_created = True
                    json.dump(receipt, stream, ensure_ascii=False, indent=2)
                    stream.write('\n')
        except Exception:
            if receipt_created and receipt_path.exists():
                receipt_path.unlink()
            for path in created_files:
                try:
                    path.unlink()
                except OSError:
                    pass
            raise
        self.stdout.write(self.style.SUCCESS('Imported %d image(s); receipt: %s' % (len(plans), receipt_path)))

    @staticmethod
    def _valid_hash(value):
        return isinstance(value, str) and len(value) == 64 and set(value.lower()) <= HEX
