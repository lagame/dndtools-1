from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0019_rule_section')]
    operations = [
        migrations.AddField(
            model_name='skillvariant', name=name,
            field=models.CharField(max_length=12, default='unknown', verbose_name=label,
                choices=[('unknown', 'Not reviewed'), ('yes', 'Allowed'),
                         ('conditional', 'Conditional'), ('no', 'Not allowed'), ('na', 'Not applicable')]),
        ) for name, label in [('retry_status', 'Retry'), ('take_10_status', 'Take 10'), ('take_20_status', 'Take 20')]
    ] + [
        migrations.AddField(model_name='skillvariant', name='check_options_notes',
                            field=models.TextField(blank=True, verbose_name='Check conditions')),
        migrations.AddField(model_name='skillvariant', name='check_options_source',
                            field=models.TextField(blank=True, verbose_name='Check rules source')),
    ]
