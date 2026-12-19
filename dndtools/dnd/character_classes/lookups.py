"""Small, bilingual reference lookups; never render thousands of initial options."""
import unicodedata
from django import forms
from django.db.models import CharField, F, Q
from django.db.models.fields.json import KeyTextTransform
from django.db.models.functions import Cast, Collate
from django.http import JsonResponse
from django.utils.translation import get_language, gettext as _
from django.views.decorators.http import require_GET
import django_filters2

from dnd.models import DndEdition, Feat, Race, Skill, PublishedTranslation


MODELS = {'feat': Feat, 'race': Race}


def display_names(objects):
    objects = list(objects)
    if not objects:
        return {}
    names = {obj.pk: obj.name for obj in objects}
    if get_language() == 'pt-br':
        for pk, name in PublishedTranslation.objects.filter(resource=objects[0]._meta.object_name,
                locale='pt-br', target_pk__in=names).values_list('target_pk', 'payload__name'):
            if name:
                names[pk] = name
    return names


def sort_name(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.casefold()) if not unicodedata.combining(c))


def skill_filter_choices():
    objects = list(Skill.objects.all())
    names = display_names(objects)
    return [('', _('Any'))] + [(str(obj.pk), names[obj.pk]) for obj in sorted(objects, key=lambda o: sort_name(names[o.pk]))]


def class_rulebook_choices():
    editions = list(DndEdition.objects.prefetch_related('rulebook_set'))
    names = display_names([book for edition in editions for book in edition.rulebook_set.all()])
    edition_names = display_names(editions)
    return [('', _('All'))] + [(edition_names[edition.pk], [(book.slug, names[book.pk])
        for book in sorted(edition.rulebook_set.all(), key=lambda b: sort_name(names[b.pk]))]) for edition in editions]


def class_edition_choices():
    editions = list(DndEdition.objects.all())
    names = display_names(editions)
    return [(obj.slug, names[obj.pk]) for obj in editions]


def matching_references(model, query):
    from dnd.search import COLLATION
    translated = PublishedTranslation.objects.filter(resource=model._meta.object_name, locale='pt-br').alias(
        _lookup_name=Collate(Cast(KeyTextTransform('name', 'payload'), CharField()), COLLATION)
    ).filter(_lookup_name__contains=query).values('target_pk')
    return model.objects.alias(_lookup_name=Collate(F('name'), COLLATION)).filter(
        Q(_lookup_name__contains=query) | Q(pk__in=translated))


def reference_labels(objects):
    objects = list(objects)
    names = display_names(objects)
    books = display_names({obj.rulebook_id: obj.rulebook for obj in objects}.values())
    return {obj.pk: '%s — %s' % (names[obj.pk], books[obj.rulebook_id]) for obj in objects}


class ReferenceWidget(forms.SelectMultiple):
    def __init__(self, model, **kwargs):
        self.model = model
        super().__init__(**kwargs)
        self.attrs.setdefault('size', 1)

    def optgroups(self, name, value, attrs=None):
        ids = [item for item in value or () if str(item).isdigit() and len(str(item)) <= 10]
        objects = list(self.model.objects.filter(pk__in=ids).select_related('rulebook'))
        self.attrs['size'] = max(1, min(3, len(objects)))
        names = reference_labels(objects)
        # Django's ModelChoiceIterator would enumerate the entire catalog here.
        self.choices = [(str(obj.pk), names[obj.pk]) for obj in objects]
        return super().optgroups(name, value, attrs)


class ReferenceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return reference_labels([obj])[obj.pk]

    def clean(self, value):
        if isinstance(value, str):
            value = [value]
        return super().clean([item for item in value or () if item])


class ReferenceFilter(django_filters2.ModelMultipleChoiceFilter):
    field_class = ReferenceField

    def __init__(self, model, **kwargs):
        super().__init__(queryset=model.objects.select_related('rulebook'), widget=ReferenceWidget(model), **kwargs)

    def filter(self, qs, value):
        return qs.filter(**{self.name + '__in': value}).distinct() if value else qs


def feat_text_filter(qs, value):
    return qs.filter(required_feats__feat__in=matching_references(Feat, value)).distinct() if value else qs


def race_text_filter(qs, value):
    return qs.filter(required_races__race__in=matching_references(Race, value)).distinct() if value else qs


@require_GET
def reference_options(request):
    model = MODELS.get(request.GET.get('kind'))
    try:
        page = int(request.GET.get('page', '1'))
    except ValueError:
        page = 0
    if model is None or page < 1:
        return JsonResponse({'error': _('Invalid search request.')}, status=400)
    query = request.GET.get('q', '').strip()[:100]
    if len(query) < 2:
        return JsonResponse({'results': [], 'more': False})
    start = (page - 1) * 20
    objects = list(matching_references(model, query).select_related('rulebook').order_by('name', 'pk')[start:start + 21])
    more = len(objects) > 20
    objects = objects[:20]
    names = display_names(objects)
    books = display_names({obj.rulebook_id: obj.rulebook for obj in objects}.values())
    response = JsonResponse({'results': [{'id': str(obj.pk), 'label': names[obj.pk],
        'original': obj.name, 'untranslated': get_language() == 'pt-br' and names[obj.pk] == obj.name,
        'book': books.get(obj.rulebook_id, obj.rulebook.name)} for obj in objects], 'more': more})
    response['Cache-Control'] = 'private, no-store'
    return response
