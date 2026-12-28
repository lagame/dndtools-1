"""Publish approved PHB feat PT-BR names from the Devir glossary JSON."""

import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dnd.editorial import source_digest
from dnd.models import Feat, PublishedTranslation, Rulebook


PAYLOAD = Path(__file__).resolve().parents[2] / 'data' / 'glossary' / 'phb_feats_pt.json'


def owner_user():
    username, email = settings.ADMINS[0]
    user = User.objects.filter(username=username, email__iexact=email).first()
    if user is None:
        raise CommandError(
            'Configured owner account %s <%s> is missing; cannot publish the translation.'
            % (username, email))
    return user


class Command(BaseCommand):
    help = 'Sync Player\'s Handbook feat PT-BR names from the approved glossary JSON.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--payload-file', default=str(PAYLOAD))

    def handle(self, *args, **options):
        data = json.loads(Path(options['payload_file']).read_text(encoding='utf-8'))
        entries = data.get('entries') or []
        if len(entries) != 109:
            raise CommandError('Expected 109 glossary entries, found %s.' % len(entries))
        rulebook = Rulebook.objects.filter(slug=data.get('rulebook_slug') or 'players-handbook-v35').first()
        if rulebook is None:
            raise CommandError('PHB rulebook was not found.')
        feats = {feat.name.strip(): feat for feat in Feat.objects.filter(rulebook=rulebook)}
        missing = [row['en'] for row in entries if row['en'].strip() not in feats]
        if missing:
            raise CommandError('Missing PHB feats for glossary: %s' % ', '.join(missing))
        changes = []
        for row in entries:
            feat = feats[row['en'].strip()]
            pt = PublishedTranslation.objects.filter(
                resource='Feat', locale='pt-br', target_pk=feat.pk).first()
            have = (pt.payload or {}).get('name') if pt else None
            if have != row['pt']:
                changes.append((feat.name, have, row['pt']))
        self.stdout.write('Would update %s feat names (%s unchanged).'
                          % (len(changes), len(entries) - len(changes)))
        for en, have, want in changes[:20]:
            self.stdout.write('  %s: %r → %r' % (en, have, want))
        if len(changes) > 20:
            self.stdout.write('  …')
        if not options['apply']:
            self.stdout.write('Dry-run only. Re-run with --apply to publish.')
            return
        owner = owner_user()
        with transaction.atomic():
            for row in entries:
                feat = feats[row['en'].strip()]
                pt = PublishedTranslation.objects.filter(
                    resource='Feat', locale='pt-br', target_pk=feat.pk).first()
                if pt is None:
                    PublishedTranslation.objects.create(
                        resource='Feat', locale='pt-br', target_pk=feat.pk,
                        payload={'name': row['pt']}, source_digest=source_digest(feat, translation=True),
                        author=owner, reviewer=owner)
                    continue
                payload = dict(pt.payload or {})
                old = payload.get('name')
                if old == row['pt']:
                    continue
                payload['name'] = row['pt']
                if old and old != row['pt']:
                    for key, value in list(payload.items()):
                        if isinstance(value, str) and old in value:
                            payload[key] = value.replace(old, row['pt'])
                pt.payload = payload
                # A glossary rename does not review the remaining rules text.
                # Preserve its source revision, including an intentionally stale
                # digest that keeps localize_record() falling back to English.
                pt.save(update_fields=['payload'])
        self.stdout.write(self.style.SUCCESS('Published %s glossary renames.' % len(changes)))
