"""Public RSS/Atom projections of the same owner-published news records."""

from datetime import date, datetime, time
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.syndication.views import Feed
from django.urls import reverse
from django.utils.cache import get_conditional_response, patch_cache_control
from django.utils.feedgenerator import Atom1Feed
from django.utils.http import quote_etag
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_safe

from dnd.localization import localize_record
from dnd.models import NewsEntry, PublishedTranslation
from dnd.news import news_today
from dnd.templatetags.catalog_html import safe_catalog_html


class AbsoluteLinks(HTMLParser):
    def __init__(self, origin):
        super().__init__(convert_charrefs=False)
        self.origin = origin
        self.parts = []

    def handle_starttag(self, tag, attrs):
        values = []
        for key, value in attrs:
            if key in ('href', 'src') and value:
                value = urljoin(self.origin, value)
            values.append(' ' + key + ('' if value is None else '="' + escape(value, quote=True) + '"'))
        self.parts.append('<' + tag + ''.join(values) + '>')

    def handle_endtag(self, tag):
        self.parts.append('</' + tag + '>')

    def handle_data(self, value):
        self.parts.append(escape(value))

    def handle_entityref(self, name):
        self.parts.append('&' + name + ';')

    def handle_charref(self, name):
        self.parts.append('&#' + name + ';')


class NewsRssFeed(Feed):
    description = gettext_lazy('News, translations and updates from the D&D Tools catalog.')
    ttl = 5
    author_name = settings.ADMINS[0][0]

    def get_object(self, request):
        return request

    def title(self, request):
        return _('D&D Tools — Project updates')

    def link(self, request):
        return 'https://' + settings.PUBLIC_HOST + reverse('index')

    def feed_url(self, request):
        return 'https://' + settings.PUBLIC_HOST + request.path

    def items(self, request):
        entries = list(NewsEntry.objects.filter(enabled=True, published__gte=date(2026, 1, 1),
            published__lte=news_today()).order_by('-published', '-pk')[:20])
        if request.LANGUAGE_CODE == 'pt-br':
            request._catalog_translations = {'NewsEntry': {row.target_pk: row for row in PublishedTranslation.objects.filter(
                resource='NewsEntry', locale='pt-br', target_pk__in=[item.pk for item in entries])}}
            for item in entries:
                if not localize_record(request, item):
                    row = request._catalog_translations['NewsEntry'][item.pk]
                    item.updated_at = max(filter(None, (item.updated_at, row.approved_at)))
        return entries

    def item_title(self, item):
        return item.title

    def item_link(self, item):
        return 'https://' + settings.PUBLIC_HOST + item.get_absolute_url()

    def item_guid(self, item):
        return self.item_link(item)

    def item_guid_is_permalink(self, item):
        return True

    def item_pubdate(self, item):
        # Legacy records preserve a publication day, not an exact posting time.
        return datetime.combine(item.published, time.min, tzinfo=ZoneInfo('America/Sao_Paulo'))

    def item_updateddate(self, item):
        return item.updated_at or self.item_pubdate(item)

    def item_description(self, item):
        origin = 'https://' + settings.PUBLIC_HOST
        parser = AbsoluteLinks(origin)
        parser.feed(safe_catalog_html(item.body_html))
        body = ''.join(parser.parts)
        if item.featured_image:
            body = '<p><img src="' + escape(urljoin(origin, item.featured_image.url), quote=True) + '" alt="' + escape(item.featured_image_alt, quote=True) + '" width="320"></p>' + body
        comments = self.item_link(item) + '?comments=1'
        return body + '<p><a href="' + escape(comments, quote=True) + '">' + escape(_('React and comment on the website')) + '</a></p>'

    def item_comments(self, item):
        return self.item_link(item) + '?comments=1'


class NewsAtomFeed(NewsRssFeed):
    feed_type = Atom1Feed


@require_safe
def news_feed(request, format='rss'):
    feed = NewsAtomFeed() if format == 'atom' else NewsRssFeed()
    feed.language = request.LANGUAGE_CODE
    response = feed(request)
    response['ETag'] = quote_etag(sha256(response.content).hexdigest())
    patch_cache_control(response, public=True, max_age=300)
    conditional = get_conditional_response(request, etag=response['ETag'], response=response)
    if request.method == 'HEAD':
        conditional.content = b''
    return conditional
