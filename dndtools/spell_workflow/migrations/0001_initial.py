from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [migrations.CreateModel(
        name='TranslationWorkItem',
        fields=[
            ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('resource', models.CharField(max_length=64)),
            ('target_pk', models.PositiveIntegerField()),
            ('locale', models.CharField(default='pt-br', max_length=8)),
            ('lane', models.CharField(max_length=64)),
            ('generation', models.PositiveIntegerField(default=1)),
            ('expires_at', models.DateTimeField()),
            ('snapshot', models.JSONField(default=dict)),
            ('state', models.CharField(default='reserved', max_length=32)),
            ('candidate_digest', models.CharField(blank=True, max_length=64)),
            ('evidence', models.JSONField(default=dict)),
            ('result', models.JSONField(default=dict)),
            ('updated_at', models.DateTimeField(auto_now=True)),
        ],
        options={'constraints': [models.UniqueConstraint(
            fields=('resource', 'target_pk', 'locale'), name='unique_translation_work_item')]},
    )]
