from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import migrations, models
from django.db.migrations.exceptions import IrreversibleError


def protect_fractional_prices(apps, schema_editor):
    Item = apps.get_model('dnd', 'Item')
    prices = Item.objects.using(schema_editor.connection.alias).exclude(price_gp=None)
    for price in prices.values_list('price_gp', flat=True).iterator():
        if price != int(price) or price > 4294967295:
            raise IrreversibleError('Item prices cannot be converted to unsigned integers without data loss.')


class Migration(migrations.Migration):
    dependencies = [('dnd', '0031_item_original_art')]

    operations = [
        migrations.AlterField(
            model_name='item', name='price_gp',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True,
                                      help_text='Price in gold pieces.',
                                      validators=[MinValueValidator(Decimal('0'))]),
        ),
        migrations.AddConstraint(
            model_name='item',
            constraint=models.CheckConstraint(condition=models.Q(price_gp__gte=0),
                                              name='item_price_gp_nonnegative'),
        ),
        migrations.RunPython(migrations.RunPython.noop, protect_fractional_prices),
    ]
