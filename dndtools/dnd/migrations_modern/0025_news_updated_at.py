from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0024_merge_deity_news')]
    operations = [
        migrations.AddField(model_name='newsentry', name='updated_at',
                            field=models.DateTimeField(auto_now=True, null=True)),
    ]
