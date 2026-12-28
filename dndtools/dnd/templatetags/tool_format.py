from decimal import Decimal
from fractions import Fraction

from django import template
from django.utils.translation import get_language

register = template.Library()


@register.filter
def tool_number(value):
    """Thousands separators and at most two decimals (12.5 gp, 4,315 gp), per language."""
    if value is None or value == '':
        return '—'
    if isinstance(value, Fraction):
        number = Decimal(value.numerator) / Decimal(value.denominator)
    else:
        number = Decimal(str(value))
    text = format(number.quantize(Decimal('0.01')), ',.2f').rstrip('0').rstrip('.')
    if get_language() == 'pt-br':
        text = text.translate(str.maketrans(',.', '.,'))
    return text


@register.filter
def tool_signed(value):
    if value is None or value == '':
        return '—'
    return '+%d' % value if value >= 0 else '−%d' % -value


@register.filter
def tool_level_factor(level):
    return '½' if level == 0 else str(level)
