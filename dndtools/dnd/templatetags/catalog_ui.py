"""Shared controls for removing an individual GET filter."""

from django import template


register = template.Library()
IGNORED = {'page', 'page_size', '_filter'}


def _choice_label(field, value):
    if field is None:
        return value
    if hasattr(field, 'queryset'):
        try:
            obj = field.queryset.filter(pk=value).first()
        except (TypeError, ValueError):
            return value
        return field.label_from_instance(obj) if obj is not None else value
    choices = field.choices if hasattr(field, 'choices') else getattr(field.widget, 'choices', ())
    for option_value, label in choices:
        if isinstance(label, (list, tuple)):
            for nested_value, nested_label in label:
                if str(nested_value) == value:
                    return str(nested_label)
        elif str(option_value) == value:
            return str(label)
    return value


@register.simple_tag(takes_context=True)
def filter_chips(context):
    request = context['request']
    form = context.get('spell_filter_form')
    if form is None and context.get('filter') is not None:
        form = context['filter'].form
    if form is None:
        return []
    chips = []
    for key, values in request.GET.lists():
        if key in IGNORED:
            continue
        field = form.fields.get(key)
        caption = field.label if field else None
        if field is None:
            base, separator, index = key.rpartition('_')
            parent = form.fields.get(base)
            widgets = getattr(getattr(parent, 'widget', None), 'widgets', ())
            if not separator or not index.isdigit() or int(index) >= len(widgets):
                continue
            field = parent
            caption = widgets[int(index)].attrs.get('aria-label', parent.label)
        for value in values:
            if not value or value.lower() == 'false' and field.__class__.__name__ == 'BooleanField':
                continue
            remaining = request.GET.copy()
            other_values = remaining.getlist(key)
            other_values.remove(value)
            if other_values:
                remaining.setlist(key, other_values)
            else:
                del remaining[key]
            remaining.pop('page', None)
            query = remaining.urlencode()
            chips.append({
                'label': '%s: %s' % (caption or key, _choice_label(field, value)),
                'url': request.path + ('?' + query if query else ''),
            })
    return chips
