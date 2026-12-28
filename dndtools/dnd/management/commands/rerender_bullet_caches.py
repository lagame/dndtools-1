"""Re-render cached *_html for fields with legacy bullet lines; sources stay untouched."""
from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import models, transaction

from dnd.utilities import update_html_cache_attributes

LEGACY_BULLET = '(^|\n)[ \t]*\u2022'


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, parser):
        parser.add_argument('--commit', action='store_true', help='Write the caches; default is a dry run.')

    def handle(self, *args, commit=False, **options):
        changed = []
        for model in apps.get_app_config('dnd').get_models():
            names = {field.name for field in model._meta.concrete_fields}
            for field in model._meta.concrete_fields:
                html_field = field.name + '_html'
                if not isinstance(field, models.TextField) or html_field not in names:
                    continue
                rows = model.objects.filter(**{field.name + '__regex': LEGACY_BULLET})
                for obj in rows:
                    before = getattr(obj, html_field)
                    update_html_cache_attributes(obj, field.name, normalize_source=False)
                    if getattr(obj, html_field) != before:
                        changed.append((model, obj.pk, html_field, getattr(obj, html_field)))
        for model, pk, html_field, _ in changed:
            self.stdout.write('%s pk=%s %s' % (model.__name__, pk, html_field))
        if commit:
            with transaction.atomic():
                for model, pk, html_field, html in changed:
                    model.objects.filter(pk=pk).update(**{html_field: html})
        self.stdout.write('%d caches %s' % (len(changed), 'updated' if commit else 'would change'))
