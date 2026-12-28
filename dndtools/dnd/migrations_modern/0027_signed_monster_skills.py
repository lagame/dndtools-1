from django.db import migrations, models


def decode_signs(apps, schema_editor):
    skills = apps.get_model('dnd', 'MonsterHasSkill').objects.using(schema_editor.connection.alias)
    skills.filter(extra__iexact='negative', ranks__gt=0).update(ranks=-models.F('ranks'), extra='')


def encode_signs(apps, schema_editor):
    skills = apps.get_model('dnd', 'MonsterHasSkill').objects.using(schema_editor.connection.alias)
    if (skills.filter(ranks__lt=0).exclude(extra='').exists()
            or skills.filter(ranks__gt=65535).exists() or skills.filter(ranks__lt=-65535).exists()):
        raise ValueError('Cannot represent these modifiers in the legacy unsigned field without data loss.')
    skills.filter(ranks__lt=0).update(ranks=-models.F('ranks'), extra='negative')


class Migration(migrations.Migration):
    dependencies = [('dnd', '0026_translationworkerreport')]
    operations = [
        migrations.AlterField(model_name='monsterhasskill', name='ranks', field=models.IntegerField()),
        migrations.RunPython(decode_signs, encode_signs),
    ]
