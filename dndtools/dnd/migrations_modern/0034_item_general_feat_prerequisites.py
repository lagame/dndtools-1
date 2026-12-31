from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0033_item_complementary_art_provenance')]

    operations = [
        migrations.AlterField(
            model_name='item', name='required_feats',
            field=models.ManyToManyField(blank=True, to='dnd.feat'),
        ),
    ]
