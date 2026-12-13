from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0020_skill_check_options')]
    operations = [
        migrations.AddField(model_name='skillvariant', name='check_options_notes_pt_br',
                            field=models.TextField(blank=True, verbose_name='Check conditions (PT-BR)')),
    ]
