from django.db import migrations, models
import dnd.models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0030_expand_item_required_extra')]

    operations = [
        migrations.AddField(
            model_name='item', name='image',
            field=models.ImageField(blank=True, help_text='Improved or commissioned item art; does not replace the original book image.', null=True, upload_to=dnd.models.item_image_filename),
        ),
        migrations.AddField(
            model_name='item', name='image_original',
            field=models.ImageField(blank=True, help_text='Original image from a printed source; preserve its source, page and credit below.', null=True, upload_to=dnd.models.item_original_image_filename),
        ),
        migrations.AddField(
            model_name='item', name='original_image_source',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name='item', name='original_image_source_page',
            field=models.CharField(blank=True, max_length=32),
        ),
        migrations.AddField(
            model_name='item', name='original_image_credit',
            field=models.CharField(blank=True, max_length=255),
        ),
    ]
