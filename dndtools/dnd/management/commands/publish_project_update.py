"""Publish or refresh a bilingual homepage project-update NewsEntry."""

import json
from datetime import date
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dnd.editorial import source_digest
from dnd.models import NewsEntry, PublishedTranslation


UPDATE_DIR = Path(__file__).resolve().parents[2] / 'data' / 'project_updates'
MIC_PREMIUM_UPDATE = UPDATE_DIR / '2026-12-07-mic-premium.json'


def load_update(path=MIC_PREMIUM_UPDATE):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def owner_user():
    username, email = settings.ADMINS[0]
    user = User.objects.filter(username=username, email__iexact=email).first()
    if user is None:
        raise CommandError(
            'Configured owner account %s <%s> is missing; cannot publish the translation.'
            % (username, email))
    return user


def find_entry(payload):
    published = date.fromisoformat(payload['published'])
    titles = payload['match_titles']
    matches = list(
        NewsEntry.objects.filter(published=published, title__in=titles).order_by('id')
    )
    if not matches:
        # Also match a PT title stored only on the translation payload.
        for row in PublishedTranslation.objects.filter(
                resource='NewsEntry', locale='pt-br').select_related():
            title = (row.payload or {}).get('title')
            if title in titles:
                entry = NewsEntry.objects.filter(pk=row.target_pk, published=published).first()
                if entry is not None:
                    matches.append(entry)
    if len(matches) > 1:
        raise CommandError(
            'Multiple NewsEntry rows match %s on %s: %s'
            % (titles, published.isoformat(), [entry.pk for entry in matches]))
    return matches[0] if matches else None


def apply_update(payload, *, create=False):
    entry = find_entry(payload)
    en = payload['en']
    pt = payload['pt_br']
    published = date.fromisoformat(payload['published'])

    if entry is None:
        if not create:
            raise CommandError(
                'NewsEntry for %s (%s) was not found. Pass --create only for a fresh catalog.'
                % (en['title'], published.isoformat()))
        entry = NewsEntry(published=published, enabled=True)

    entry.title = en['title']
    entry.body = en['body']
    entry.enabled = True
    entry.save()

    owner = owner_user()
    PublishedTranslation.objects.update_or_create(
        resource='NewsEntry',
        target_pk=entry.pk,
        locale='pt-br',
        defaults={
            'payload': {'title': pt['title'], 'body': pt['body']},
            'source_digest': source_digest(entry, translation=True),
            'author': owner,
            'reviewer': owner,
        },
    )
    return entry


class Command(BaseCommand):
    help = (
        'Refresh the Dec 7, 2026 Magic Item Compendium Premium homepage update '
        'with the approved epic EN/PT-BR copy.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument(
            '--create',
            action='store_true',
            help='Create the NewsEntry when missing (local/test only).',
        )
        parser.add_argument(
            '--update-file',
            default=str(MIC_PREMIUM_UPDATE),
            help='Path to the project-update JSON payload.',
        )

    def handle(self, *args, **options):
        payload = load_update(options['update_file'])
        entry = find_entry(payload)
        self.stdout.write(
            'Target: %s (%s); existing pk=%s'
            % (payload['en']['title'], payload['published'],
               entry.pk if entry else 'missing'))
        if not options['apply']:
            self.stdout.write('Dry run only. Pass --apply after a verified database backup.')
            return
        with transaction.atomic():
            entry = apply_update(payload, create=options['create'])
        self.stdout.write(self.style.SUCCESS(
            'Published NewsEntry pk=%s with PT-BR translation.' % entry.pk))
