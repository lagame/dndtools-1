from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0021_skill_check_options_pt_br')]
    operations = [
        migrations.AddField(model_name='domainvariant', name='spell_references', field=models.JSONField(blank=True, default=list)),
        migrations.CreateModel(name='Pantheon', fields=[
            ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('name', models.CharField(max_length=64, unique=True)),
            ('slug', models.SlugField(max_length=64, unique=True)),
            ('source_url', models.URLField(blank=True)),
        ], options={'ordering': ['name']}),
        migrations.AddField(model_name='deity', name='pantheons', field=models.ManyToManyField(blank=True, related_name='deities', to='dnd.pantheon')),
        migrations.CreateModel(name='DeityPortfolio', fields=[
            ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('name', models.CharField(max_length=255, unique=True)),
            ('slug', models.SlugField(max_length=200, unique=True)),
            ('source_url', models.URLField(blank=True)),
        ], options={'ordering': ['name']}),
        migrations.AddField(model_name='deity', name='portfolios', field=models.ManyToManyField(blank=True, related_name='deities', to='dnd.deityportfolio')),
        migrations.AddField(model_name='deity', name='alignments', field=models.CharField(blank=True, max_length=128)),
        migrations.AddField(model_name='deity', name='portfolio', field=models.TextField(blank=True)),
        migrations.AddField(model_name='deity', name='portfolio_html', field=models.TextField(blank=True, editable=False)),
        migrations.AddField(model_name='deity', name='favored_weapons', field=models.TextField(blank=True)),
        migrations.AddField(model_name='deity', name='favored_weapons_html', field=models.TextField(blank=True, editable=False)),
        migrations.AddField(model_name='deity', name='source_url', field=models.URLField(blank=True)),
        migrations.AddField(model_name='deity', name='source_references', field=models.JSONField(blank=True, default=list)),
        migrations.AddField(model_name='deity', name='domain_references', field=models.JSONField(blank=True, default=list)),
    ]
