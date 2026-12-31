"""Import reviewed complementary illustrations without replacing source scans."""
import hashlib
import json
import shutil
from pathlib import Path, PurePosixPath

from PIL import Image
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dnd.editorial import source_digest
from dnd.models import Item


SCHEMA = 'dndtools.item-complementary-art.v1'


def item_state(item):
    return Item.objects.filter(pk=item.pk).values().get()


def state_digest(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


class Command(BaseCommand):
    help = 'Validate or import hash-bound complementary item illustrations.'

    def add_arguments(self, parser):
        parser.add_argument('manifest', type=Path)
        parser.add_argument('--commit', action='store_true')
        parser.add_argument('--receipt', type=Path)

    def handle(self, *args, **options):
        path = options['manifest'].resolve()
        raw = path.read_bytes()
        data = json.loads(raw)
        entries = data.get('entries', [])
        if data.get('schema') != SCHEMA or not 1 <= len(entries) <= 100:
            raise CommandError('Unsupported or empty complementary-art manifest.')
        if data.get('review', {}).get('decision') != 'approved':
            raise CommandError('Exact art review required.')
        plans, seen = [], set()
        for row in entries:
            required = ('item_id', 'expected_name', 'expected_rulebook_id', 'expected_item_sha256',
                        'image_file', 'sha256', 'width', 'height', 'credit', 'prompt_sha256')
            if any(key not in row for key in required):
                raise CommandError('Missing identity, art or provenance fields.')
            pk = row['item_id']
            if not isinstance(pk, int) or pk in seen:
                raise CommandError('Duplicate or invalid item ID.')
            seen.add(pk)
            relative = PurePosixPath(row['image_file'])
            if relative.is_absolute() or '..' in relative.parts or relative.suffix.lower() != '.png':
                raise CommandError('Unsafe or unsupported image path.')
            source = (path.parent / Path(*relative.parts)).resolve()
            if path.parent not in source.parents or not source.is_file():
                raise CommandError('Image is missing or outside the manifest directory.')
            image_bytes = source.read_bytes()
            if hashlib.sha256(image_bytes).hexdigest() != row['sha256']:
                raise CommandError('Image hash mismatch.')
            if (len(row['prompt_sha256']) != 64 or
                    any(c not in '0123456789abcdef' for c in row['prompt_sha256'])):
                raise CommandError('Invalid prompt hash.')
            with Image.open(source) as image:
                image.verify()
            with Image.open(source) as image:
                if (image.format != 'PNG' or image.size != (row['width'], row['height']) or
                        not 1 <= min(image.size) <= max(image.size) <= 4096):
                    raise CommandError('Unexpected image format or dimensions.')
            if not isinstance(row['credit'], str) or not 1 <= len(row['credit'].strip()) <= 255:
                raise CommandError('Art credit required.')
            item = Item.objects.filter(pk=pk).first()
            if not item or item.name != row['expected_name'] or item.rulebook_id != row['expected_rulebook_id']:
                raise CommandError('Item identity mismatch.')
            if state_digest(item_state(item)) != row['expected_item_sha256']:
                raise CommandError('Item state changed; refresh and review the manifest.')
            if item.image or item.image_provenance or item.image_credit:
                raise CommandError('Complementary art or its provenance already exists.')
            plans.append((row, source))
        if not options['commit']:
            self.stdout.write('Validated %d complementary illustrations; no changes made.' % len(plans))
            return
        receipt_path = options.get('receipt')
        if not receipt_path or receipt_path.exists():
            raise CommandError('A new receipt path is required.')
        receipt = dict(schema=SCHEMA, manifest_sha256=hashlib.sha256(raw).hexdigest(), items=[])
        created, receipt_created = [], False
        try:
            with transaction.atomic():
                objects = Item.objects.select_for_update().order_by('pk').in_bulk(sorted(seen))
                for row, source in plans:
                    item = objects[row['item_id']]
                    before = item_state(item)
                    if state_digest(before) != row['expected_item_sha256']:
                        raise CommandError('Item changed while acquiring its lock.')
                    fingerprints = (source_digest(item), source_digest(item, translation=True))
                    relative = Path('item_art') / ('%s.png' % item.pk)
                    destination = Path(settings.MEDIA_ROOT).resolve() / relative
                    if destination.exists():
                        raise CommandError('Destination already exists; refusing to overwrite it.')
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, destination)
                    created.append(destination)
                    if hashlib.sha256(destination.read_bytes()).hexdigest() != row['sha256']:
                        raise CommandError('Copied image hash mismatch.')
                    item.image.name = relative.as_posix()
                    item.image_provenance = 'generated'
                    item.image_credit = row['credit']
                    item.save(update_fields=('image', 'image_provenance', 'image_credit'))
                    item.refresh_from_db()
                    after = item_state(item)
                    for key, value in before.items():
                        if key not in ('image', 'image_provenance', 'image_credit') and after[key] != value:
                            raise CommandError('Unexpected item field change: %s.' % key)
                    if fingerprints != (source_digest(item), source_digest(item, translation=True)):
                        raise CommandError('Illustration changed an editorial fingerprint.')
                    receipt['items'].append(dict(item_id=item.pk, name=item.name,
                        rulebook_id=item.rulebook_id, image_file=item.image.name,
                        image_sha256=row['sha256'], provenance='generated', credit=row['credit'],
                        prompt_sha256=row['prompt_sha256']))
                receipt_path.parent.mkdir(parents=True, exist_ok=True)
                with receipt_path.open('x', encoding='utf-8') as file:
                    receipt_created = True
                    json.dump(receipt, file, ensure_ascii=False, indent=2)
        except Exception:
            if receipt_created:
                receipt_path.unlink(missing_ok=True)
            for file in created:
                file.unlink(missing_ok=True)
            raise
        self.stdout.write('Imported %d complementary illustrations.' % len(plans))
