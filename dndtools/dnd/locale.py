"""Public URL language selection, independent of the catalog theme."""

from urllib.parse import unquote, urlsplit, urlunsplit

from django.conf import settings
from django.http import HttpResponseNotFound, HttpResponseRedirect
from django.middleware.csrf import get_token
from django.template.loader import render_to_string
from django.utils import translation
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods


def preferred_language(request):
    stored = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)
    if stored in ('en-us', 'pt-br'):
        return stored
    preferred = request.META.get('HTTP_ACCEPT_LANGUAGE', '').split(',', 1)[0].lower()
    return 'pt-br' if preferred.startswith('pt') else 'en-us'


@never_cache
def localized_page_not_found(request, exception):
    language = 'pt-br' if request.path_info.startswith('/pt-br/') else preferred_language(request)
    with translation.override(language):
        response = HttpResponseNotFound(render_to_string('404.html', {
            'requested_path': request.path_info,
            'csrf_token': get_token(request),
        }))
    response['Content-Language'] = language
    return response


class PublicLocaleMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        if path == '/' and preferred_language(request) == 'pt-br':
            return HttpResponseRedirect('/pt-br/' + ('?' + request.META['QUERY_STRING'] if request.META.get('QUERY_STRING') else ''))
        if path == '/privacy/' and request.GET.get('lang', '').lower() == 'pt':
            return HttpResponseRedirect('/pt-br/privacy/')
        if path.startswith('/' + settings.ADMIN_URL):
            language = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME, 'en-us')
            if language not in ('en-us', 'pt-br'):
                language = 'en-us'
        else:
            language = 'pt-br' if path.startswith('/pt-br/') else 'en-us'
        translation.activate(language)
        request.LANGUAGE_CODE = language
        try:
            response = self.get_response(request)
            response.headers.setdefault('Content-Language', language)
            return response
        finally:
            translation.deactivate()


def _decoded_path(path):
    decoded = unquote(path or '')
    if '\\' in decoded or '\x00' in decoded:
        return ''
    return decoded


def _is_language_switch_path(path):
    if path == '/pt-br':
        path = '/'
    elif path.startswith('/pt-br/'):
        path = path[len('/pt-br'):]
    return path == '/language' or path.startswith('/language/')


def safe_language_next(next_url):
    """Return a same-origin path that cannot loop through /language/."""
    parsed = urlsplit(next_url or '/')
    path = _decoded_path(parsed.path)
    if (parsed.scheme or parsed.netloc or not path.startswith('/') or path.startswith('//')
            or _is_language_switch_path(path)):
        return urlsplit('/')
    return parsed._replace(path=path, fragment='')


def _language_switch_params(request):
    source = request.POST if request.method == 'POST' else request.GET
    language = source.get('language')
    if language not in ('en-us', 'pt-br'):
        language = 'en-us'
    return language, source.get('next', '/')


@never_cache
@require_http_methods(['GET', 'HEAD', 'POST'])
def switch_language(request):
    language, next_url = _language_switch_params(request)
    parsed = safe_language_next(next_url)
    path = parsed.path
    if path.startswith('/pt-br/'):
        path = path[len('/pt-br'):]
    elif path == '/pt-br':
        path = '/'
    is_admin = path.startswith('/' + settings.ADMIN_URL)
    is_forum = path == '/forum' or path.startswith('/forum/')
    if language == 'pt-br' and not is_admin and not is_forum:
        path = '/pt-br' + path
    response = HttpResponseRedirect(urlunsplit(('', '', path, parsed.query, '')))
    response.set_cookie(settings.LANGUAGE_COOKIE_NAME, language, max_age=31536000,
                        secure=not settings.DEBUG, httponly=True, samesite='Lax')
    response['X-Robots-Tag'] = 'noindex, nofollow'
    return response
