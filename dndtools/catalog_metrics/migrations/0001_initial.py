from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [migrations.CreateModel(
        name='CatalogSnapshot',
        fields=[('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('day', models.DateField()),
                ('scope', models.CharField(default='primary-catalog-v2', max_length=40)),
                ('observed_at', models.DateTimeField()),
                ('totals', models.JSONField())],
        options={'ordering': ('day',), 'constraints': [models.UniqueConstraint(fields=('day', 'scope'), name='catalog_metrics_day_scope')]}),
    ]
