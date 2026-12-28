from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(name='ExpertNote', fields=[
            ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('resource', models.CharField(max_length=64)),
            ('target_pk', models.PositiveIntegerField()),
            ('locale', models.CharField(default='pt-br', max_length=8)),
            ('content', models.JSONField(default=dict)),
            ('status', models.CharField(default='draft', max_length=16)),
            ('source_digest', models.CharField(max_length=64)),
            ('revision', models.PositiveIntegerField(default=1)),
            ('updated_at', models.DateTimeField(auto_now=True)),
        ], options={'indexes': [models.Index(fields=['resource', 'target_pk', 'locale', 'status'], name='expert_notes_record_idx')]}),
        migrations.CreateModel(name='ExpertNoteOperation', fields=[
            ('id', models.UUIDField(editable=False, primary_key=True, serialize=False)),
            ('actor_id', models.PositiveIntegerField()),
            ('actor', models.CharField(max_length=64)),
            ('request_digest', models.CharField(max_length=64)),
            ('before', models.JSONField(null=True)),
            ('after', models.JSONField()),
            ('created_at', models.DateTimeField(auto_now_add=True)),
            ('note', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='expert_notes.expertnote')),
        ]),
    ]
