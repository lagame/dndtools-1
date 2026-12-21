"""Select matching source variants together, so editions cannot borrow each other's rules."""
from dnd.models import SkillVariant


def matching_variants(values):
    variants = SkillVariant.objects.select_related('rulebook', 'rulebook__dnd_edition', 'skill')
    edition = values.get('edition', '3.5')
    if edition not in ('3.0', '3.5'):
        edition = '3.5'
    variants = variants.filter(rulebook__dnd_edition__system='DnD ' + edition)
    for field in ('retry_status', 'take_10_status', 'take_20_status'):
        value = values.get(field)
        if value == 'possible':
            variants = variants.filter(**{field + '__in': ('yes', 'conditional')})
        elif value in dict(SkillVariant.CHECK_OPTIONS):
            variants = variants.filter(**{field: value})
    return variants.order_by('-rulebook__dnd_edition__core', '-rulebook__published', 'pk')
