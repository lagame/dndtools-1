from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0021_skill_check_options_pt_br')]
    operations = [
        migrations.AddField(model_name='newsentry', name='publication_key',
                            field=models.SlugField(blank=True, max_length=96, null=True, unique=True)),
        migrations.AddField(model_name='newsentry', name='featured_image',
                            field=models.ImageField(blank=True, upload_to='news/%Y/%m', verbose_name='Featured image',
                                help_text='Static JPEG, PNG or WebP up to 8 MiB. Stored as a thumbnail of at most 960 × 640 pixels and 128 KiB; the original is not kept.')),
        migrations.AddField(model_name='newsentry', name='featured_image_alt',
                            field=models.CharField(blank=True, max_length=240, verbose_name='Image description')),
    ]
