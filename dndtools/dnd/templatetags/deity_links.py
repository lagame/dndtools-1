"""Keep imported catalog references in the selected public language."""
from django import template
from django.utils.translation import get_language

register = template.Library()


@register.filter
def catalog_locale_url(value):
    url = str(value or '')
    if not url.startswith('/') or url.startswith('//') or '\\' in url:
        return ''
    if get_language() == 'pt-br' and not url.startswith('/pt-br/'):
        return '/pt-br' + url
    return url
