"""Publish the Devir PT-BR term for Flat-Footed (desprevenido)."""

import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dnd.editorial import source_digest
from dnd.models import PublishedTranslation, RuleCondition


PAYLOAD = Path(__file__).resolve().parents[2] / 'data' / 'glossary' / 'flat_footed_pt.json'


def owner_user():
    username, email = settings.ADMINS[0]
    user = User.objects.filter(username=username, email__iexact=email).first()
    if user is None:
        raise CommandError(
            'Configured owner account %s <%s> is missing; cannot publish the translation.'
            % (username, email))
    return user


def load_payload(path=PAYLOAD):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def find_condition(en_name):
    matches = list(RuleCondition.objects.filter(name__iexact=en_name).order_by('id'))
    if not matches:
        raise CommandError('RuleCondition %r was not found.' % en_name)
    if len(matches) > 1:
        raise CommandError(
            'Multiple RuleCondition rows named %r: %s'
            % (en_name, [row.pk for row in matches]))
    return matches[0]


def wrong_flat_footed_translations():
    """Find published PT rows that still call flat-footed 'surpreso'."""
    rows = []
    for row in PublishedTranslation.objects.filter(
            resource='RuleCondition', locale='pt-br').order_by('id'):
        payload = row.payload or {}
        text = ' '.join(str(payload.get(key, '')) for key in ('name', 'description')).lower()
        if 'surpreso' in text and 'desprevenido' not in text:
            condition = RuleCondition.objects.filter(pk=row.target_pk).first()
            name = (condition.name if condition is not None else '').lower()
            if 'flat' in name or 'foot' in name or 'flat' in text or 'foot' in text:
                rows.append(row)
    return rows


def apply_translation(payload):
    condition = find_condition(payload['en_name'])
    owner = owner_user()
    PublishedTranslation.objects.update_or_create(
        resource='RuleCondition',
        target_pk=condition.pk,
        locale='pt-br',
        defaults={
            'payload': {
                'name': payload['pt_br']['name'],
                'description': payload['pt_br']['description'],
            },
            'source_digest': source_digest(condition, translation=True),
            'author': owner,
            'reviewer': owner,
        },
    )
    return condition


class Command(BaseCommand):
    help = (
        'Publish the approved Devir PT-BR glossary entry for Flat-Footed as '
        'Desprevenido (not surpreso).'
    )

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument(
            '--payload-file',
            default=str(PAYLOAD),
            help='Path to the glossary JSON payload.',
        )

    def handle(self, *args, **options):
        payload = load_payload(options['payload_file'])
        condition = find_condition(payload['en_name'])
        existing = PublishedTranslation.objects.filter(
            resource='RuleCondition', target_pk=condition.pk, locale='pt-br').first()
        wrong = wrong_flat_footed_translations()
        self.stdout.write(
            'Target: %s pk=%s; existing PT name=%s; wrong surpreso rows=%s'
            % (condition.name, condition.pk,
               (existing.payload or {}).get('name') if existing else 'missing',
               [row.target_pk for row in wrong]))
        if not options['apply']:
            self.stdout.write('Dry run only. Pass --apply after a verified database backup.')
            return
        with transaction.atomic():
            condition = apply_translation(payload)
            for row in wrong:
                if row.target_pk == condition.pk:
                    continue
                target = RuleCondition.objects.filter(pk=row.target_pk).first()
                if target is None:
                    continue
                row.payload = {
                    'name': payload['pt_br']['name'],
                    'description': payload['pt_br']['description'],
                }
                row.source_digest = source_digest(target, translation=True)
                row.save(update_fields=['payload', 'source_digest', 'approved_at'])
        published = PublishedTranslation.objects.get(
            resource='RuleCondition', target_pk=condition.pk, locale='pt-br')
        self.stdout.write(self.style.SUCCESS(
            'Published %s -> %s (pk=%s)'
            % (condition.name, published.payload['name'], condition.pk)))
