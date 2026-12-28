import json
from pathlib import Path

from django.core.management.base import BaseCommand

from catalog_metrics.service import measure, record_measurement


class Command(BaseCommand):
    help = 'Record actual catalog coverage; never translate or publish catalog content.'

    def add_arguments(self, parser):
        parser.add_argument('--export', type=Path, help='Export observation without saving a database snapshot.')

    def handle(self, *args, **options):
        data = measure()
        if options['export']:
            with options['export'].open('x', encoding='utf8') as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
            self.stdout.write('Measurement exported; database unchanged.')
        else:
            row = record_measurement(data)
            self.stdout.write(f'Measurement recorded for {row.day}; catalog content unchanged.')
