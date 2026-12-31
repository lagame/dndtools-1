"""Source checks shared by trusted equipment publishers."""
from types import SimpleNamespace
from uuid import UUID

from django.core.exceptions import ValidationError
from django.db import transaction

from dnd.models import Rulebook
from dnd.utilities import update_html_cache_attributes


def validate_item_description_source(description):
    preview = SimpleNamespace(description=description)
    update_html_cache_attributes(preview, 'description')
    if preview.description != description:
        raise ValidationError('Normalize the English source typography before reviewing the final package.')
    return preview.description_html


def validate_book_scope(package, defaults):
    scope = package.get('book_scope')
    if scope is None:
        return list(defaults)
    if not isinstance(scope, list) or not 1 <= len(scope) <= 10:
        raise ValidationError('Provide one to ten source book identities.')
    if any(not isinstance(row, dict) or set(row) != {'id', 'slug'}
           or type(row['id']) is not int or row['id'] <= 0
           or not isinstance(row['slug'], str) or not row['slug'] for row in scope):
        raise ValidationError('Every source book needs a positive integer ID and its exact slug.')
    expected = {row['id']: row['slug'] for row in scope}
    if len(expected) != len(scope):
        raise ValidationError('Source book identities must not be repeated.')
    actual = dict(Rulebook.objects.filter(pk__in=expected).values_list('pk', 'slug'))
    if actual != expected:
        raise ValidationError('A source book identity changed or does not exist. Refresh the reviewed package.')
    return sorted(expected)


def validate_note_rebindings(existing, plans):
    """Require an explicit, unchanged plan for every existing editorial note."""
    from expert_notes.service import validate_content

    fields = {'id', 'locale', 'status', 'content', 'expected_revision', 'operation_id'}
    if not isinstance(plans, list) or len(plans) != len(existing):
        raise ValidationError('Review every existing note before correcting its item.')
    notes = {row['id']: row for row in existing}
    seen, operations = set(), set()
    for plan in plans:
        if (not isinstance(plan, dict) or set(plan) != fields
                or type(plan['id']) is not int or plan['id'] in seen
                or plan['id'] not in notes):
            raise ValidationError('Invalid or repeated note identity.')
        old = notes[plan['id']]
        if (type(plan['expected_revision']) is not int
                or plan['expected_revision'] != old['revision']
                or plan['locale'] != old['locale'] or plan['status'] != old['status']
                or plan['content'] != old['content']):
            raise ValidationError('Rebinding must preserve the reviewed note revision, text and state.')
        try:
            operation = UUID(plan['operation_id'])
        except (ValueError, TypeError, AttributeError):
            raise ValidationError('Provide a unique note operation UUID.')
        if operation in operations:
            raise ValidationError('Repeated note operation UUID.')
        validate_content(plan['content'])
        seen.add(plan['id'])
        operations.add(operation)


@transaction.atomic
def rebind_reviewed_notes(actor, item, plans):
    """Rebind fully reviewed notes through the canonical service, atomically."""
    from dnd.editorial import owner, source_digest
    from dnd.models import Item
    from expert_notes.models import ExpertNote
    from expert_notes.service import save_note

    if not owner(actor):
        raise PermissionError('Editorial owner required.')
    item = Item.objects.select_for_update().get(pk=item.pk)
    existing = list(ExpertNote.objects.select_for_update().filter(
        resource='Item', target_pk=item.pk).order_by('pk').values())
    validate_note_rebindings(existing, plans)
    digest = source_digest(item)
    return [save_note(actor, dict(plan, actor='Codex: reviewed equipment source correction',
                resource='Item', target_pk=item.pk, source_digest=digest))
            for plan in plans]
