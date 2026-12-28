"""Refresh explicitly selected item HTML without editing source or translations."""
import hashlib
import json

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dnd.models import Item
from dnd.utilities import update_html_cache_attributes


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, parser):
        parser.add_argument('--ids', nargs='+', type=int, required=True)
        parser.add_argument('--commit', action='store_true')

    @transaction.atomic
    def handle(self, *args, ids, commit=False, **options):
        ids = set(ids)
        if not ids or min(ids) <= 0:
            raise CommandError('Positive item IDs are required.')
        # Lock before reading/rendering, so a concurrent editor cannot have its
        # newly rendered cache replaced by HTML from an older source.
        items = list(Item.objects.select_for_update().filter(pk__in=ids).order_by('pk'))
        if {item.pk for item in items} != ids:
            raise CommandError('One or more requested items do not exist; nothing updated.')
        journal = []
        for item in items:
            source, before = item.description, item.description_html
            update_html_cache_attributes(item, 'description', normalize_source=False)
            if item.description != source:
                raise CommandError('Renderer changed source; transaction aborted.')
            after = item.description_html
            if before == after:
                continue
            if commit:
                Item.objects.filter(pk=item.pk).update(description_html=after)
            journal.append({
                'id': item.pk,
                'source_sha256': hashlib.sha256(source.encode('utf-8')).hexdigest(),
                'before': before, 'after': after,
            })
        self.stdout.write(json.dumps({
            'status': 'committed' if commit else 'dry_run',
            'checked': len(items), 'changed': len(journal), 'journal': journal,
        }, ensure_ascii=False))
