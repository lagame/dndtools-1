# Generated manually for special-abilities catalog kind.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dnd', '0017_catalog_original_images'),
    ]

    operations = [
        migrations.AlterField(
            model_name='supplementalentry',
            name='kind',
            field=models.CharField(
                choices=[
                    ('mysteries', 'Shadow casting mysteries'),
                    ('invocations', 'Invocations'),
                    ('psionics', 'Psionic powers'),
                    ('auras', 'Auras'),
                    ('maneuvers', 'Martial maneuvers'),
                    ('monstrous-traits', 'Monstrous traits'),
                    ('special-abilities', 'Habilidades especiais'),
                ],
                max_length=24,
            ),
        ),
        migrations.CreateModel(
            name='SpecialAbilityDetail',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('ability_type', models.CharField(
                    blank=True,
                    choices=[('Ex', 'Extraordinary'), ('Su', 'Supernatural'), ('Sp', 'Spell-like')],
                    max_length=2,
                )),
                ('role', models.CharField(
                    blank=True,
                    choices=[('attack', 'Special attack'), ('quality', 'Special quality')],
                    max_length=8,
                )),
                ('activation', models.CharField(blank=True, max_length=100)),
                ('uses', models.CharField(blank=True, max_length=100)),
                ('save_dc', models.CharField(blank=True, max_length=100)),
                ('entry', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='ability_detail',
                    to='dnd.supplementalentry',
                )),
                ('monsters', models.ManyToManyField(
                    blank=True,
                    related_name='supplemental_abilities',
                    to='dnd.monster',
                )),
            ],
        ),
    ]
