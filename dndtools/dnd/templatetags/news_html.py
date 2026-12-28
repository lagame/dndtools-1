"""Owner-authored news may cite HTTPS sources and local evidence images."""
import re
import nh3
from django import template
from django.utils.safestring import mark_safe
from dnd.templatetags.catalog_html import _internal_link

register = template.Library()


def _news_attribute(tag, attribute, value):
    if tag == 'img' and attribute == 'src':
        return value if re.fullmatch(r'/media/news-evidence/[a-z0-9/-]+\.(?:png|webp|jpg)', value) else None
    return value


_cleaner = nh3.Cleaner(
    tags={'a', 'b', 'blockquote', 'br', 'caption', 'code', 'dd', 'del', 'div', 'dl', 'dt',
          'em', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'hr', 'i', 'img', 'ins', 'li', 'ol',
          'p', 'pre', 's', 'small', 'span', 'strong', 'sub', 'sup', 'table', 'tbody', 'td',
          'tfoot', 'th', 'thead', 'tr', 'u', 'ul'},
    attributes={'a': {'href', 'title'}, 'img': {'src', 'alt'}, 'p': {'style'}, 'span': {'style'},
                'td': {'colspan', 'rowspan', 'style'}, 'th': {'colspan', 'rowspan', 'scope', 'style'}},
    attribute_filter=_news_attribute,
    allowed_classes={'span': {'caps', 'errata-old', 'errata-new'}, 'p': {'gray-box', 'footnote'}},
    filter_style_properties={'text-align', 'vertical-align', 'white-space', 'padding-left', 'padding-right', 'color'},
    url_schemes={'https'}, url_relative=_internal_link,
    clean_content_tags={'script', 'style', 'iframe', 'object', 'svg', 'math'},
    link_rel='noopener noreferrer',
)


@register.filter
def safe_news_html(value):
    return mark_safe(_cleaner.clean(str(value or '')))
