"""Source checks shared by trusted equipment publishers."""
from types import SimpleNamespace

from django.core.exceptions import ValidationError

from dnd.models import Rulebook
from dnd.utilities import update_html_cache_attributes


def validate_item_description_source(description):
    preview = SimpleNamespace(description=description)
    update_html_cache_attributes(preview, 'description')
    if preview.description != description:
        raise ValidationError('Normalize the English source typography before reviewing the final package.')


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
