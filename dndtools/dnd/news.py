"""Public news permalink and the owner's publication form."""

from datetime import datetime
from html import unescape
import re
from zoneinfo import ZoneInfo

from django import forms
from django.conf import settings
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET
from django.utils.translation import gettext_lazy as _
from django.utils.text import Truncator
from django.utils.html import strip_tags

from dnd.localization import localize_record
from dnd.models import NewsEntry
from dnd.news_images import prepare_news_image
from dnd.templatetags.news_html import safe_news_html


def news_today():
    return datetime.now(ZoneInfo('America/Sao_Paulo')).date()


def news_excerpt(body_html):
    """Use the opening paragraph as plain text; keep the full article at its URL."""
    clean = str(safe_news_html(body_html))
    paragraphs = re.findall(r'<p\b[^>]*>(.*?)</p>', clean, re.I | re.S)
    source = next((paragraph for paragraph in paragraphs if strip_tags(paragraph).strip()), clean)
    text = strip_tags(re.sub(r'</(?:p|div|li|td|th|tr|h[1-6])\s*>|<br\s*/?>', ' ', source, flags=re.I))
    text = ' '.join(unescape(text).split())
    return Truncator(text).words(48)


class NewsEntryForm(forms.ModelForm):
    featured_image_alt_pt_br = forms.CharField(label=_('Image description (PT-BR)'), max_length=240, required=False)

    class Meta:
        model = NewsEntry
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from dnd.models import PublishedTranslation
        self.published_translation = (PublishedTranslation.objects.filter(resource='NewsEntry', target_pk=self.instance.pk, locale='pt-br').first() if self.instance.pk else None)
        if self.published_translation:
            self.fields['featured_image_alt_pt_br'].initial = self.published_translation.payload.get('featured_image_alt', '')

    def clean_featured_image(self):
        image = self.cleaned_data.get('featured_image')
        if image and not getattr(image, '_committed', False):
            # Validation happens before persistence, for both add and replace.
            return prepare_news_image(image)
        return image

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('featured_image') and not (cleaned.get('featured_image_alt') or '').strip():
            self.add_error('featured_image_alt', _('Describe the featured image for readers who cannot see it.'))
        if cleaned.get('featured_image') and self.published_translation and not (cleaned.get('featured_image_alt_pt_br') or '').strip():
            self.add_error('featured_image_alt_pt_br', _('Describe the featured image in Brazilian Portuguese.'))
        return cleaned


@require_GET
def news_detail(request, news_id):
    if 'sid' in request.GET:
        query = request.GET.copy()
        query.pop('sid')
        return HttpResponseRedirect(request.path + ('?' + query.urlencode() if query else ''))
    entry = get_object_or_404(NewsEntry, pk=news_id, enabled=True, published__lte=news_today())
    fallback = localize_record(request, entry)
    return render(request, 'dnd/news/detail.html', {
        'news_entry': entry, 'news_author': settings.ADMINS[0][0],
        'news_detail': True,
        'news_longform': len(unescape(strip_tags(re.sub(
            r'</(?:p|div|li|td|th|tr|h[1-6])\s*>|<br\s*/?>', ' ', entry.body_html,
            flags=re.I))).split()) >= 800,
        'translation_fallback': fallback,
    })
