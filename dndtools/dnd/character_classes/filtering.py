"""Class-filter semantics: explicit numeric choices and alignment compatibility."""
import re

from django import forms
from django.utils.translation import gettext_lazy as _
import django_filters2


ALIGNMENTS = frozenset(('LG', 'LN', 'LE', 'NG', 'N', 'NE', 'CG', 'CN', 'CE'))
PHRASES = {'lawful good': 'LG', 'lawful neutral': 'LN', 'lawful evil': 'LE',
           'neutral good': 'NG', 'neutral evil': 'NE', 'chaotic good': 'CG',
           'chaotic neutral': 'CN', 'chaotic evil': 'CE', 'true neutral': 'N'}


def alignment_options(value):
    """Return allowed canonical alignments, or None for absent/conditional text.

    Operates on the original EN restriction, never on a translated display label.
    Unrecognized prose is retained as unresolved, not guessed from keyword hits.
    """
    text = re.sub(r'\s+', ' ', value.casefold().strip()).strip(' .')
    text = text.replace('netural', 'neutral').replace('non-', 'non')
    if not text:
        return None
    if re.search(r'deity|cleric|tribe|weapon entry|inner truth|robe', text):
        return None
    text = re.sub(r'\((?:usually chaotic evil|typically nature-aligned|outsider)\)', '', text).strip(' .')
    if text == 'any':
        return ALIGNMENTS
    if text in ('neutral', 'one aspect must be neutral', 'any neutral'):
        return frozenset(a for a in ALIGNMENTS if 'N' in a) if text != 'neutral' else frozenset(('N',))
    if text.startswith(('any but ', 'any except ')):
        excluded = alignment_options(text.split(' ', 2)[2])
        return ALIGNMENTS - excluded if excluded is not None else None
    # Conjunctive axis restrictions; all tokens must be recognized.
    tokens = re.sub(r'^(?:any )?', '', text).replace('good. nonchaotic', 'good nonchaotic')
    tokens = re.sub(r'\b(and|or)\b|[,;.]', ' ', tokens).split()
    restrictions = {'good': lambda a: a.endswith('G'), 'evil': lambda a: a.endswith('E'),
                    'lawful': lambda a: a.startswith('L'), 'chaotic': lambda a: a.startswith('C'),
                    'nongood': lambda a: not a.endswith('G'), 'nonevil': lambda a: not a.endswith('E'),
                    'nonlawful': lambda a: not a.startswith('L'), 'nonchaotic': lambda a: not a.startswith('C')}
    if tokens and all(token in restrictions for token in tokens):
        # "Any good or chaotic" is an explicit union, unlike "nonevil and nonchaotic".
        combine = any if ' or ' in text else all
        return frozenset(a for a in ALIGNMENTS if combine(restrictions[t](a) for t in tokens))
    remaining = text.removeprefix('any ')
    result = set()
    for phrase, code in PHRASES.items():
        pattern = r'\b' + phrase + r'\b'
        if re.search(pattern, remaining):
            result.add(code)
            remaining = re.sub(pattern, ' ', remaining)
    if re.search(r'\bneutral\b', remaining):
        result.add('N')
        remaining = re.sub(r'\bneutral\b', ' ', remaining)
    for word in ('lawful', 'chaotic', 'good', 'evil'):
        if re.search(r'\b' + word + r'\b', remaining):
            result.update(a for a in ALIGNMENTS if restrictions[word](a))
            remaining = re.sub(r'\b' + word + r'\b', ' ', remaining)
    remaining = re.sub(r'\b(?:or|and)\b|[,;.]|\s', '', remaining)
    return frozenset(result) if result and not remaining else None


def selected_alignments(order, moral):
    order = order or ('L', 'N', 'C')
    moral = moral or ('G', 'N', 'E')
    return {('N' if a == b == 'N' else a + b) for a in order for b in moral}


def filter_alignments(qs, order, moral, include_unresolved=False):
    if not order and not moral:
        return qs
    wanted = selected_alignments(order, moral)
    ids = []
    for pk, text in qs.values_list('pk', 'alignment'):
        allowed = alignment_options(text)
        if (allowed is None and include_unresolved) or (allowed is not None and wanted & allowed):
            ids.append(pk)
    return qs.filter(pk__in=ids)


class NumericClassChoice(django_filters2.MultipleChoiceFilter):
    def filter(self, qs, value):
        return qs.filter(**{self.name + '__in': value}).distinct() if value else qs


class AlignmentAxis(django_filters2.MultipleChoiceFilter):
    def __init__(self, **kwargs):
        super().__init__(widget=forms.CheckboxSelectMultiple, **kwargs)

    def filter(self, qs, value):
        # Applied together after the other criteria: OR within an axis, AND across axes.
        return qs


class IncludeUnresolvedAlignment(django_filters2.Filter):
    field_class = forms.BooleanField

    def filter(self, qs, value):
        return qs
