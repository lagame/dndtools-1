from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0027_signed_monster_skills')]
    operations = [
        migrations.AlterField(
            model_name='characterclassvariantrequiresfeat',
            name='extra',
            field=models.CharField(blank=True, max_length=255),
        ),
    ]
