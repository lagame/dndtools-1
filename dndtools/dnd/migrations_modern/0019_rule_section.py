from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dnd', '0018_specialabilitydetail'),
    ]

    operations = [
        migrations.AddField(
            model_name='rule',
            name='section',
            field=models.CharField(
                blank=True,
                db_index=True,
                help_text='Optional rules section path segment, e.g. "combat".',
                max_length=32,
            ),
        ),
        migrations.AddField(
            model_name='rule',
            name='subsection',
            field=models.CharField(
                blank=True,
                db_index=True,
                help_text='Optional rules subsection path segment, e.g. "special-attacks".',
                max_length=32,
            ),
        ),
    ]
