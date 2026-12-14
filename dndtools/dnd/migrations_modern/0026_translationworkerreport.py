from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0025_news_updated_at')]
    operations = [migrations.CreateModel(
        name='TranslationWorkerReport',
        fields=[
            ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('run_id', models.CharField(max_length=64, unique=True)),
            ('snapshot', models.JSONField(default=dict)),
            ('reported_at', models.DateTimeField(auto_now=True)),
        ], options={'ordering': ('-reported_at',)},
    )]
