from django.core.management.base import BaseCommand

from dnd.models import Monster, Rulebook


def _rulebook_queryset():
    return Rulebook.objects.filter(name__iexact='Monster Manual v.3.5')


class Command(BaseCommand):
    help = (
        'Audita monstros do Monster Manual v.3.5 para anomalias conhecidas '
        '(level_adjustment fora de faixa plausivel) e mostra contagem de fichas '
        'impactadas por abreviacoes EN em PT.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--fix-level-adjustment',
            action='store_true',
            help='Corrige level_adjustment absurdo (abs > 20) para NULL.',
        )

    def handle(self, *args, **options):
        books = _rulebook_queryset()
        if not books.exists():
            self.stdout.write('Rulebook "Monster Manual v.3.5" nao encontrado.')
            return

        monsters = Monster.objects.filter(rulebook__in=books).order_by('name', 'pk')
        total = monsters.count()
        outliers = monsters.filter(level_adjustment__isnull=False).exclude(level_adjustment__range=(-20, 20))

        self.stdout.write(f'Monstros no MM v3.5: {total}')
        self.stdout.write(f'Outliers de level_adjustment (abs > 20): {outliers.count()}')

        for monster in outliers[:50]:
            self.stdout.write(
                f' - #{monster.pk} {monster.name}: level_adjustment={monster.level_adjustment}'
            )

        # O problema de abreviacoes em PT era de template e impactava toda ficha renderizada.
        self.stdout.write(
            'Fichas potencialmente impactadas por abreviacoes EN em PT (antes do patch): '
            f'{total}'
        )

        if options['fix_level_adjustment']:
            updated = outliers.update(level_adjustment=None)
            self.stdout.write(f'Corrigidos level_adjustment outlier -> NULL: {updated}')
