import re
from django import forms
from django.utils import formats
from django.utils.translation import gettext_lazy as _

from django_filters2.widgets import RangeWidget, LookupTypeWidget


class RangeDecimalField(forms.DecimalField):
    def to_python(self, value):
        if self.localize and isinstance(value, str):
            value = value.strip()
            decimal = formats.get_format('DECIMAL_SEPARATOR')
            thousands = formats.get_format('THOUSAND_SEPARATOR')
            whole, separator, fraction = value.partition(decimal)
            # Accept correctly grouped numbers copied from localized catalog prices.
            if thousands and thousands != decimal and re.fullmatch(
                    r'[+-]?\d{1,3}(?:' + re.escape(thousands) + r'\d{3})+', whole):
                value = whole.replace(thousands, '') + separator + fraction
        return super().to_python(value)


class RangeField(forms.MultiValueField):
    widget = RangeWidget(attrs={"class":"range"})

    def __init__(self, *args, **kwargs):
        fields = (
            RangeDecimalField(localize=kwargs.get('localize', False)),
            RangeDecimalField(localize=kwargs.get('localize', False)),
        )
        super(RangeField, self).__init__(fields, *args, **kwargs)

    def compress(self, data_list):
        if data_list:
            lower, upper = data_list
            if lower is not None and upper is not None and lower > upper:
                raise forms.ValidationError(
                    _('The maximum must be greater than or equal to the minimum.'), code='invalid_range')
            return slice(*data_list)
        return None

class LookupTypeField(forms.MultiValueField):
    def __init__(self, field, lookup_choices, *args, **kwargs):
        fields = (
            field,
            forms.ChoiceField(choices=lookup_choices)
        )
        defaults = {
            'widgets': [f.widget for f in fields],
        }
        widget = LookupTypeWidget(**defaults)
        kwargs['widget'] = widget
        super(LookupTypeField, self).__init__(fields, *args, **kwargs)

    def compress(self, data_list):
        return data_list
