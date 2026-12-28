"""Private management interface. No HTTP endpoint and no implicit publication."""
import collections
import json
import sys

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from dnd.editorial import owner, translatable_fields
from dnd.models import PublishedTranslation, Spell
from dnd.translation_progress import translation_state
from spell_workflow import service


class Command(BaseCommand):
    help = 'Read inventory/export or explicitly manage the spell translation lane.'

    def add_arguments(self, parser):
        parser.add_argument('operation', choices=('inventory', 'export', 'reserve', 'renew', 'release', 'review', 'recover'))

    def handle(self, *args, **options):
        op = options['operation']
        try:
            request = json.load(sys.stdin)
            if not isinstance(request, dict):
                raise ValueError('Object required')
            if op in ('inventory', 'export'):
                if connection.vendor != 'mysql':
                    raise ValueError('Read snapshot requires the deployed database engine')
                with connection.cursor() as cursor:
                    cursor.execute('SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ')
                    cursor.execute('SET SESSION TRANSACTION READ ONLY')
                with transaction.atomic():
                    result = self.read(op, request)
            else:
                actor = next(u for u in User.objects.filter(is_active=True, is_superuser=True) if owner(u))
                pk = request['id']
                if op == 'reserve':
                    result = service.reserve(pk, actor)
                elif op in ('renew', 'release'):
                    result = service.renew(pk, actor, request['claim'], release=op == 'release')
                elif op == 'recover':
                    result = service.recover_claim(pk, actor, request['claim'])
                else:
                    result = service.review(pk, actor, request['claim'], request['payload'], request['evidence'])
        except Exception as error:
            # Do not echo payloads, credentials or transport configuration.
            raise CommandError('Spell operation refused (%s).' % type(error).__name__) from None
        self.stdout.write(json.dumps(result, ensure_ascii=False, default=str))

    def read(self, op, request):
        qs = Spell.objects.select_related('rulebook__dnd_edition', 'school').prefetch_related('class_levels').order_by('pk')
        if op == 'export':
            ids = request.get('ids')
            if not isinstance(ids, list) or not 1 <= len(ids) <= 10 or len(ids) != len(set(ids)):
                raise ValueError('Export needs one to ten unique IDs')
            qs = qs.filter(pk__in=ids)
            if qs.count() != len(ids):
                raise ValueError('Missing ID')
        translations = {r.target_pk: r for r in PublishedTranslation.objects.filter(resource='Spell', locale='pt-br')}
        rows, books = [], {}
        for spell in qs:
            status = translation_state(spell, translations.get(spell.pk))
            scope = service.eligible(spell)
            row = {'id': spell.pk, 'name': spell.name, 'book_id': spell.rulebook_id,
                   'book': spell.rulebook.name, 'edition': spell.rulebook.dnd_edition.name,
                   'system': spell.rulebook.dnd_edition.system, 'page': spell.page,
                   'state': status, 'eligible': scope, 'path': spell.get_absolute_url(),
                   'chars': sum(map(len, translatable_fields(spell).values()))}
            if op == 'export':
                row.update(source=translatable_fields(spell), snapshot={
                    'source': service.source_snapshot(spell), 'translation': service.translation_snapshot(spell)})
            rows.append(row)
            book = books.setdefault(spell.rulebook_id, {'id': spell.rulebook_id, 'name': spell.rulebook.name,
                'counts': collections.Counter(), 'excluded': 0})
            if scope:
                book['counts'][status] += 1
            else:
                book['excluded'] += 1
        return {'at': timezone.now().isoformat(), 'rows': rows, 'books': sorted(books.values(),
                key=lambda b: (sum(v for k, v in b['counts'].items() if k not in ('current', 'empty')), b['name']))}
