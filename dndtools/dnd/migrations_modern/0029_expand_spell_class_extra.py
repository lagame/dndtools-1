from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0028_expand_class_feat_requirement')]
    operations = [
        migrations.AlterField(
            model_name='spellclasslevel', name='extra',
            field=models.CharField(blank=True, max_length=255),
        ),
    ]
