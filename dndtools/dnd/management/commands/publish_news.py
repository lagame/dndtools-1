"""Owner-operated JSON publication with exact preview, thumbnail and receipt."""

from datetime import date
from hashlib import sha256
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dnd.editorial import source_digest
from dnd.management.commands.publish_project_update import owner_user
from dnd.models import NewsEntry, PublishedTranslation
from dnd.news_images import prepare_news_image
from dnd.templatetags.catalog_html import safe_catalog_html
from dnd.utilities import update_html_cache_attributes


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.links.append(dict(attrs).get('href', ''))

    def handle_data(self, value):
        self.text.append(value)


class Command(BaseCommand):
    help = 'Preview or publish one bilingual news post from JSON. Only the configured owner is credited.'

    def add_arguments(self, parser):
        parser.add_argument('--file', required=True)
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--expected-sha256')
        parser.add_argument('--backup-dir')

    def handle(self, *args, **options):
        try:
            result = self.publish(options)
        except (ValidationError, ValueError, OSError, KeyError, TypeError, NewsEntry.DoesNotExist) as error:
            raise CommandError(str(error)) from error
        self.stdout.write(json.dumps(result, ensure_ascii=False, default=str))

    def publish(self, options):
        path = Path(options['file']).resolve(strict=True)
        if path.stat().st_size > 1024 * 1024:
            raise CommandError('The JSON file must be smaller than 1 MiB.')
        payload = json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(payload, dict) or set(payload) - {'key', 'id', 'published', 'enabled', 'en', 'pt_br', 'image'}:
            raise CommandError('Use only key, id, published, enabled, en, pt_br and image.')
        key = payload.get('key', '')
        if not isinstance(key, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,95}', key):
            raise CommandError('key must be a stable lowercase slug of up to 96 characters.')
        published = date.fromisoformat(payload['published'])
        enabled = payload.get('enabled', True)
        if not isinstance(enabled, bool):
            raise CommandError('enabled must be true or false.')
        if 'id' in payload and (type(payload['id']) is not int or payload['id'] < 1):
            raise CommandError('id must be a positive existing news ID.')
        prepared = None
        image_sha = None
        image_spec = payload.get('image')
        if image_spec is not None:
            if not isinstance(image_spec, dict) or set(image_spec) != {'path', 'alt_en', 'alt_pt_br'}:
                raise CommandError('image must contain path, alt_en and alt_pt_br, or be null to remove it.')
            for name in ('alt_en', 'alt_pt_br'):
                if not isinstance(image_spec[name], str) or not 1 <= len(image_spec[name].strip()) <= 240:
                    raise CommandError(name + ' must contain 1 to 240 characters.')
            image_path = Path(image_spec['path'])
            if not image_path.is_absolute():
                image_path = path.parent / image_path
            if image_path.stat().st_size > 8 * 1024 * 1024:
                raise CommandError('The source image must be smaller than 8 MiB.')
            raw = image_path.read_bytes()
            image_sha = sha256(raw).hexdigest()
            prepared = prepare_news_image(ContentFile(raw, name=image_path.name))
        texts = {}
        previews = {}
        for locale in ('en', 'pt_br'):
            item = payload[locale]
            if not isinstance(item, dict) or set(item) != {'title', 'body'}:
                raise CommandError(locale + ' must contain title and body.')
            if not isinstance(item['title'], str) or not 1 <= len(item['title'].strip()) <= 64:
                raise CommandError(locale + '.title must contain 1 to 64 characters.')
            if not isinstance(item['body'], str) or not item['body'].strip():
                raise CommandError(locale + '.body is required.')
            rendered = SimpleNamespace(body=item['body'])
            update_html_cache_attributes(rendered, 'body')
            parser = Links()
            parser.feed(safe_catalog_html(rendered.body_html))
            if '":/' in ''.join(parser.text) or '":http' in ''.join(parser.text):
                raise CommandError(locale + ': a Textile link did not render. Use a label without commas, # or &.')
            texts[locale] = {'title': item['title'].strip(), 'body': rendered.body}
            previews[locale] = {'title': item['title'].strip(), 'html': safe_catalog_html(rendered.body_html), 'links': parser.links}
        with transaction.atomic():
            if 'id' in payload:
                entry = NewsEntry.objects.select_for_update().get(pk=payload['id'])
                if entry.publication_key and entry.publication_key != key:
                    raise CommandError('This ID belongs to another publication key.')
                if NewsEntry.objects.filter(publication_key=key).exclude(pk=entry.pk).exists():
                    raise CommandError('The key already belongs to another news post.')
            else:
                entry = NewsEntry.objects.select_for_update().filter(publication_key=key).first()
            translation = (PublishedTranslation.objects.select_for_update().filter(resource='NewsEntry', target_pk=entry.pk, locale='pt-br').first() if entry else None)
            before = None if entry is None else {
                'id': entry.pk, 'key': entry.publication_key, 'published': entry.published.isoformat(),
                'title': entry.title, 'body': entry.body, 'enabled': entry.enabled,
                'image': entry.featured_image.name, 'image_alt': entry.featured_image_alt,
                'translation': translation.payload if translation else None,
                'translation_digest': translation.source_digest if translation else None,
            }
            approval = digest({'payload': payload, 'image_sha256': image_sha, 'before': before})
            result = {'status': 'preview', 'key': key, 'id': entry.pk if entry else None,
                      'approval_sha256': approval, 'preview': previews,
                      'image': {'bytes': prepared.size, 'max_dimensions': [960, 640], 'format': 'WebP'} if prepared else None}
            if not options['apply']:
                return result
            if options['expected_sha256'] != approval:
                raise CommandError('Preview hash changed or is missing. Preview again and pass its approval_sha256.')
            same_image = True
            if prepared:
                same_image = False
                if entry and entry.featured_image:
                    with entry.featured_image.open('rb') as image:
                        same_image = sha256(image.read()).digest() == sha256(prepared.read()).digest()
                    prepared.seek(0)
                same_image = same_image and entry.featured_image_alt == image_spec['alt_en'].strip()
            elif 'image' in payload:
                same_image = bool(entry and not entry.featured_image)
            desired_pt = dict(texts['pt_br'])
            if prepared:
                desired_pt['featured_image_alt'] = image_spec['alt_pt_br'].strip()
            elif entry and entry.featured_image and 'image' not in payload:
                desired_pt['featured_image_alt'] = (translation.payload if translation else {}).get('featured_image_alt', entry.featured_image_alt)
            if (entry and entry.publication_key == key and entry.published == published and entry.enabled == enabled
                    and entry.title == texts['en']['title'] and entry.body == texts['en']['body'] and same_image
                    and translation and translation.payload == desired_pt
                    and translation.source_digest == source_digest(entry, translation=True)):
                result.update(status='unchanged', id=entry.pk, path=entry.get_absolute_url(), image_path=entry.featured_image.name)
                return result
            if not options['backup_dir']:
                raise CommandError('--backup-dir is required when applying a publication.')
            backup_dir = Path(options['backup_dir']).resolve()
            backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            backup_path = backup_dir / (key + '-' + approval[:16] + '.before.json')
            if backup_path.exists():
                if json.loads(backup_path.read_text(encoding='utf-8')) != before:
                    raise CommandError('The existing backup differs from the current record.')
            else:
                with backup_path.open('x', encoding='utf-8') as backup:
                    os.chmod(backup_path, 0o600)
                    json.dump(before, backup, ensure_ascii=False)
            if entry and entry.featured_image and 'image' in payload:
                image_backup = backup_path.with_suffix('.webp')
                if not image_backup.exists():
                    with entry.featured_image.open('rb') as old_image:
                        with image_backup.open('xb') as backup:
                            os.chmod(image_backup, 0o600)
                            backup.write(old_image.read())
                result['previous_image_backup'] = str(image_backup)
            actor = owner_user()
            entry = entry or NewsEntry()
            entry.publication_key = key
            entry.published = published
            entry.title = texts['en']['title']
            entry.body = texts['en']['body']
            entry.enabled = enabled
            pt = dict(texts['pt_br'])
            if prepared:
                entry.featured_image = prepared
                entry.featured_image_alt = image_spec['alt_en'].strip()
                pt['featured_image_alt'] = image_spec['alt_pt_br'].strip()
            elif 'image' in payload:
                entry.featured_image = ''
                entry.featured_image_alt = ''
            elif entry.featured_image:
                pt['featured_image_alt'] = (translation.payload if translation else {}).get('featured_image_alt', entry.featured_image_alt)
            entry.full_clean()
            entry.save()
            PublishedTranslation.objects.update_or_create(resource='NewsEntry', target_pk=entry.pk, locale='pt-br', defaults={
                'payload': pt, 'source_digest': source_digest(entry, translation=True), 'author': actor, 'reviewer': actor,
            })
            result.update(status='published', id=entry.pk, path=entry.get_absolute_url(),
                          image_path=entry.featured_image.name, backup=str(backup_path), source_digest=source_digest(entry, translation=True))
            receipt = backup_dir / (key + '-' + approval[:16] + '.receipt.json')
            receipt.write_text(json.dumps(result, ensure_ascii=False, default=str), encoding='utf-8')
        return result
