# -*- coding: utf-8 -*-
import os
from pathlib import PurePosixPath
from urllib import parse as urlparse
from django import template
from django.utils.safestring import mark_safe
import dndproject.settings
from dnd.catalog_images import catalog_image_url, preferred_catalog_image_url


register = template.Library()


class SetVarNode(template.Node):

    def __init__(self, var_name, var_value):
        self.var_name = var_name
        self.var_value = var_value

    def render(self, context):
        try:
            value = template.Variable(self.var_value).resolve(context)
        except template.VariableDoesNotExist:
            value = ""
        context[self.var_name] = value
        return u""


def set_var(parser, token):
    """
        {% set <var_name>  = <var_value> %}
    """
    parts = token.split_contents()
    if len(parts) < 4:
        raise template.TemplateSyntaxError("'set' tag must be of the form:  {% set <var_name>  = <var_value> %}")
    return SetVarNode(parts[1], parts[3])


def _absolute_url(url):
    if url.startswith('http://') or url.startswith('https://'):
        return url
    domain = dndproject.settings.PUBLIC_HOST
    scheme = 'https' if dndproject.settings.FORCE_HTTPS else 'http'
    return '%s://%s%s' % (scheme, domain, url)


@register.simple_tag
def static(filename, flags=''):
    """
        see http://insist.sk/blog/django/149.html
    """
    flags = set(f.strip() for f in flags.split(','))
    url = urlparse.urljoin(dndproject.settings.STATIC_URL, filename)
    if 'absolute' in flags:
        url = _absolute_url(url)
    if (filename.endswith('.css') or filename.endswith('.js')) and 'no-timestamp' not in flags or \
       'timestamp' in flags:
        fullname = os.path.join(dndproject.settings.STATICFILES_DIRS[0], filename)
        if os.path.exists(fullname):
            url += '?%d' % os.path.getmtime(fullname)
    return url


@register.simple_tag
def media(filename, flags=''):
    """
        see http://insist.sk/blog/django/149.html
    """
    flags = set(f.strip() for f in flags.split(','))
    url = urlparse.urljoin(dndproject.settings.MEDIA_URL, filename)
    if 'absolute' in flags:
        url = _absolute_url(url)
    if (filename.endswith('.css') or filename.endswith('.js')) and 'no-timestamp' not in flags or \
       'timestamp' in flags:
        fullname = os.path.join(dndproject.settings.MEDIA_ROOT, filename)
        if os.path.exists(fullname):
            url += '?%d' % os.path.getmtime(fullname)
    return url


@register.simple_tag
def available_catalog_image(image):
    """Use the existing media volume when a legacy image is actually present."""
    return catalog_image_url(image)


@register.simple_tag(takes_context=True)
def preferred_catalog_image(context, obj):
    """Honor My D&D preference for original book art when an original file exists."""
    return preferred_catalog_image_url(
        obj, prefer_original=bool(context.get('prefer_original_art')))

register.tag('set', set_var)
