from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0029_expand_spell_class_extra')]
    operations = [
        migrations.AlterField(
            model_name='item', name='required_extra',
            field=models.CharField(
                blank=True, max_length=255,
                help_text='Anything extra in Prerequisites field. No textile!',
            ),
        ),
    ]
