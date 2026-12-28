"""Count published content; never infer historical coverage from approval dates."""
from datetime import datetime, timezone as datetime_timezone
from zoneinfo import ZoneInfo

from django.apps import apps
from django.conf import settings
from django.core.cache import cache
from django.db import DatabaseError
from django.utils import timezone

from .models import CatalogSnapshot

SCOPE = 'primary-catalog-v2'
CATEGORIES = ('Spell', 'Feat', 'CharacterClass', 'Race', 'Monster', 'Item', 'Skill')
CACHE_KEY = 'public-catalog-metrics-v2'


def measure():
    from django.db import models
    from dnd.editorial import source_digest, translatable_fields, UNTRANSLATED_FIELDS
    translations = apps.get_model('dnd', 'PublishedTranslation').objects.filter(
        locale='pt-br', resource__in=CATEGORIES).values_list('resource', 'target_pk', 'source_digest', 'payload')
    by_resource = {name: {} for name in CATEGORIES}
    for resource, pk, source_hash, payload in translations:
        by_resource[resource][pk] = (source_hash, payload)
    categories = []
    for resource in CATEGORIES:
        model = apps.get_model('dnd', resource)
        total, portuguese = model.objects.count(), 0
        fields = [f.name for f in model._meta.concrete_fields
                  if isinstance(f, (models.CharField, models.TextField))
                  and f.name not in UNTRANSLATED_FIELDS and not f.name.endswith('_html')]
        for obj in model.objects.filter(pk__in=by_resource[resource]).only('pk', *fields).iterator(chunk_size=250):
            source_hash, payload = by_resource[resource][obj.pk]
            # Match the public localization gate: stale translations are hidden
            # from readers, so they cannot be advertised as available here.
            if source_hash != source_digest(obj, translation=True) or not isinstance(payload, dict):
                continue
            if any(isinstance(payload.get(key), str) and payload[key].strip()
                   for key in translatable_fields(obj) if key != 'source_url'):
                portuguese += 1
        categories.append({'resource': resource, 'total': total, 'portuguese': portuguese,
                           'percent': round(100 * portuguese / total, 1) if total else 0})
    total = sum(row['total'] for row in categories)
    portuguese = sum(row['portuguese'] for row in categories)
    return {'scope': SCOPE, 'observed_at': datetime.now(datetime_timezone.utc).isoformat(),
            'total': total, 'portuguese': portuguese,
            'percent': round(100 * portuguese / total, 1) if total else 0,
            'publications': apps.get_model('dnd', 'Rulebook').objects.count(),
            'categories': categories}


def record_measurement(data):
    """Explicit collector only: one observation per day, retaining its real time."""
    if data.get('scope') != SCOPE:
        raise ValueError('Incompatible metric definition')
    observed = datetime.fromisoformat(data['observed_at'])
    if timezone.is_naive(observed) or observed > datetime.now(datetime_timezone.utc):
        raise ValueError('A real, timezone-aware observation is required')
    if any(type(data.get(key)) is not int or data[key] < 0 for key in ('total', 'portuguese')) or data['portuguese'] > data['total']:
        raise ValueError('Invalid catalog counts')
    day = observed.astimezone(ZoneInfo('America/Sao_Paulo')).date()
    # This app stores UTC even on the legacy USE_TZ=False installation. Local
    # clock time is not monotonic across daylight-saving transitions.
    stored_time = observed.astimezone(datetime_timezone.utc)
    if not settings.USE_TZ:
        stored_time = stored_time.replace(tzinfo=None)
    row, created = CatalogSnapshot.objects.get_or_create(day=day, scope=SCOPE,
        defaults={'observed_at': stored_time, 'totals': data})
    if not created:
        # The timestamp predicate is atomic: an older concurrent collector cannot
        # replace a newer observation, even when both read the same initial row.
        CatalogSnapshot.objects.filter(pk=row.pk, observed_at__lt=stored_time).update(
            observed_at=stored_time, totals=data)
        row.refresh_from_db()
    cache.delete(CACHE_KEY)
    return row


def public_panel():
    cached = cache.get(CACHE_KEY)
    if cached is not None:
        return cached
    data = measure()
    # A rollout may precede the migration. Live totals still work; no invented past.
    try:
        rows = list(CatalogSnapshot.objects.filter(scope=SCOPE).order_by('-day'))
    except DatabaseError:
        rows = []
    history = [{'date': row.day.isoformat(), 'total': row.totals['total'],
                'portuguese': row.totals['portuguese'],
                'observed_at': row.totals['observed_at']} for row in reversed(rows)]
    data['history'] = history
    cache.set(CACHE_KEY, data, 300)
    return data
