"""Owner-only translation coverage, retained candidates and EN/PT comparison."""
import collections
from datetime import datetime, timezone as datetime_timezone
from functools import wraps

from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, render
from django.urls import NoReverseMatch
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from dnd.editorial import FIELD_LABELS, RESOURCE_LABELS, model_for, owner, source_digest, translatable_fields
from dnd.models import EditorialProposal, PublishedTranslation, Rulebook, TranslationWorkerReport
from dnd.translation_glossary import relevant_terms
from dnd.translation_progress import STATES, coverage, normalized, translation_state, display_time


def private_view(view):
    @staff_member_required
    @never_cache
    @require_GET
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not owner(request.user):
            return HttpResponseForbidden()
        return view(request, *args, **kwargs)
    return wrapped


def retained_records(report):
    result = []
    items = report.snapshot.get('retained', []) if report else []
    grouped = collections.defaultdict(set)
    for item in items:
        grouped[item['resource']].add(item['id'])
    objects = {}
    for resource, ids in grouped.items():
        model = model_for(resource)
        related = [f.name for f in model._meta.fields if f.many_to_one]
        for pk, obj in model.objects.select_related(*related).in_bulk(ids).items():
            objects[resource, pk] = obj
    translations = {(row.resource, row.target_pk): row for row in PublishedTranslation.objects.filter(
        locale='pt-br', resource__in=grouped, target_pk__in={pk for ids in grouped.values() for pk in ids})}
    for item in items:
        item = dict(item)
        retry = parse_datetime(item['retry_after'])
        item['waiting'] = retry > datetime.now(datetime_timezone.utc)
        item['resource_label'] = RESOURCE_LABELS[item['resource']]
        item['retry_date'] = display_time(retry)
        obj = objects.get((item['resource'], item['id']))
        if obj is None:
            continue
        item['name'] = translatable_fields(obj).get('name') or str(obj)
        row = translations.get((item['resource'], item['id']))
        # Successful subsequent publication or a changed EN source resolves an old quarantine.
        if source_digest(obj, translation=True) != item['source_digest'] or translation_state(obj, row) == 'current':
            continue
        result.append(item)
    return result


@private_view
def central(request):
    data = coverage(request.GET.get('refresh') == '1')
    resource = request.GET.get('resource', '')
    state = request.GET.get('state', '')
    book = request.GET.get('book', '')
    query = request.GET.get('q', '').strip()[:200]
    rows = data['rows']
    if resource:
        rows = [row for row in rows if row['resource'] == resource]
    if book == 'shared':
        rows = [row for row in rows if not row['books']]
    elif book:
        try:
            book_id = int(book)
        except ValueError:
            book_id = -1
        rows = [row for row in rows if book_id in row['books']]
    if query:
        needle = normalized(query)
        rows = [row for row in rows if needle in row['search']]
    counts = collections.Counter(row['state'] for row in rows)
    total = len(rows)
    translatable = total - counts['empty']
    cards = [{'state': key, 'label': label, 'count': counts[key]} for key, label in STATES.items()]
    books = list(Rulebook.objects.order_by('name').values('id', 'name'))
    book_map = {row['id']: row for row in books}
    grouped = collections.defaultdict(collections.Counter)
    for row in rows:
        for pk in row['books']:
            grouped[pk][row['state']] += 1
    book_rows = []
    for pk, numbers in grouped.items():
        if pk not in book_map:
            continue
        number = sum(numbers.values()) - numbers['empty']
        book_rows.append({'id': pk, 'name': book_map[pk]['name'], 'total': number,
                          'current': numbers['current'],
                          'percent': round(100 * numbers['current'] / number) if number else 0})
    book_rows.sort(key=lambda row: normalized(row['name']))
    if state:
        rows = [row for row in rows if row['state'] == state]
    ordering = request.GET.get('order', 'name')
    rows = sorted(rows, key=(lambda row: row['published_at'] or timezone.datetime.min.replace(tzinfo=timezone.get_current_timezone()))
                  if ordering == 'recent' else lambda row: row['search'], reverse=ordering == 'recent')
    page = Paginator(rows, 50).get_page(request.GET.get('page'))
    for row in page:
        row['state_label'] = STATES[row['state']]
        row['resource_label'] = RESOURCE_LABELS[row['resource']]
        row['book_names'] = ', '.join(book_map[pk]['name'] for pk in row['books'] if pk in book_map)
    filters = request.GET.copy()
    filters.pop('page', None)
    filters.pop('refresh', None)
    report = TranslationWorkerReport.objects.first()
    retained = retained_records(report)
    return render(request, 'admin/editorial/translation_central.html', {
        'title': _('Translation central'), 'cards': cards, 'total': total,
        'percent': round(100 * counts['current'] / translatable) if translatable else 0,
        'page': page, 'books': books, 'book_rows': book_rows,
        'resources': [(key, RESOURCE_LABELS[key]) for key in sorted({r['resource'] for r in data['rows']})],
        'states': STATES.items(), 'selected_resource': resource, 'selected_state': state,
        'selected_book': book, 'query': query, 'ordering': ordering,
        'filter_query': filters.urlencode(), 'calculated_at': data['calculated_at'],
        'report': report, 'retained': [row for row in retained if row['waiting']],
        'worker_state_label': {'running': _('Running'), 'completed': _('Completed'),
                               'interrupted': _('Interrupted'), 'failed': _('Failed')}.get(report.snapshot.get('status')) if report else '',
        'retry_records': [row for row in retained if not row['waiting']],
        'worker_stale': bool(report and report.snapshot.get('status') == 'running' and
                             (datetime.now(datetime_timezone.utc) - display_time(report.reported_at)).total_seconds() > 300),
        'reported_at': display_time(report.reported_at) if report else None,
    })


@private_view
def comparison(request, resource, target_pk):
    try:
        model = model_for(resource)
    except ValueError:
        raise Http404
    obj = get_object_or_404(model, pk=target_pk)
    fields = translatable_fields(obj)
    row = PublishedTranslation.objects.filter(resource=resource, target_pk=target_pk, locale='pt-br').first()
    candidate_run = request.GET.get('candidate_run', '')
    candidate, candidate_fresh = None, False
    if candidate_run:
        report = get_object_or_404(TranslationWorkerReport, run_id=candidate_run)
        candidate = next((item for item in report.snapshot.get('retained', [])
                          if item['resource'] == resource and item['id'] == target_pk), None)
        if candidate is None:
            raise Http404
        candidate_fresh = candidate['source_digest'] == source_digest(obj, translation=True)
    payload = candidate['candidate'] if candidate else (row.payload if row else {})
    comparison_rows = [{'label': FIELD_LABELS.get(key, key), 'original': value,
                        'translated': payload.get(key, ''), 'missing': not payload.get(key)}
                       for key, value in fields.items()]
    try:
        path = obj.get_absolute_url()
        if path.startswith('/pt-br/'):
            path = path[len('/pt-br'):]
    except (AttributeError, TypeError, NoReverseMatch):
        path = None
    state = translation_state(obj, row, fields)
    history = EditorialProposal.objects.filter(resource=resource, target_pk=target_pk,
                                                action='translate').select_related('author', 'reviewer')[:20]
    published_names = [(item['name'], item['translated_name']) for item in coverage()['rows']
                       if item['state'] == 'current' and item['translated_name']]
    terms = relevant_terms('\n'.join(fields.values()), published_names)
    return render(request, 'admin/editorial/translation_comparison.html', {
        'title': _('Compare translation'), 'record': obj, 'resource': resource,
        'resource_label': RESOURCE_LABELS[resource], 'record_id': target_pk,
        'rows': comparison_rows, 'translation': row, 'state_label': STATES[state],
        'state': state, 'candidate': candidate, 'candidate_run': candidate_run,
        'candidate_fresh': candidate_fresh, 'history': history, 'terms': terms,
        'public_path': path,
    })


def correction_initial(request, obj):
    """Prefill the existing editorial form; does not approve or publish anything."""
    if not owner(request.user):
        return {}
    run_id = request.GET.get('candidate_run')
    if run_id:
        report = get_object_or_404(TranslationWorkerReport, run_id=run_id)
        candidate = next((item for item in report.snapshot.get('retained', [])
                          if item['resource'] == obj._meta.object_name and item['id'] == obj.pk), None)
        if candidate and candidate['candidate'] and candidate['source_digest'] == source_digest(obj, translation=True):
            return candidate['candidate']
        return {}
    row = PublishedTranslation.objects.filter(resource=obj._meta.object_name, target_pk=obj.pk, locale='pt-br').first()
    return row.payload if row else {}
