# Generated manually for preferred original catalog art.

from django.db import migrations, models
import dnd.models


class Migration(migrations.Migration):

    dependencies = [
        ('dnd', '0016_monster_image'),
    ]

    operations = [
        migrations.AddField(
            model_name='characterclass',
            name='image',
            field=models.ImageField(
                blank=True,
                help_text='Displayed art (improved when available). Auto-resized to 500px * 500px max, jpeg only plz.',
                null=True,
                upload_to=dnd.models.CharacterClass.image_filename,
            ),
        ),
        migrations.AddField(
            model_name='characterclass',
            name='image_original',
            field=models.ImageField(
                blank=True,
                help_text='Original book art kept when improved art replaces image.',
                null=True,
                upload_to=dnd.models.CharacterClass.image_original_filename,
            ),
        ),
        migrations.AddField(
            model_name='monster',
            name='image_original',
            field=models.ImageField(
                blank=True,
                help_text='Original book art kept when improved art replaces image.',
                null=True,
                upload_to=dnd.models.Monster.image_original_filename,
            ),
        ),
        migrations.AlterField(
            model_name='monster',
            name='image',
            field=models.ImageField(
                blank=True,
                help_text='Displayed art (improved when available). Auto-resized to 500px * 500px max, jpeg only plz.',
                null=True,
                upload_to=dnd.models.Monster.image_filename,
            ),
        ),
        migrations.AddField(
            model_name='race',
            name='image_original',
            field=models.ImageField(
                blank=True,
                help_text='Original book art kept when improved art replaces image.',
                null=True,
                upload_to=dnd.models.Race.image_original_filename,
            ),
        ),
        migrations.AlterField(
            model_name='race',
            name='image',
            field=models.ImageField(
                blank=True,
                help_text='Displayed art (improved when available). Auto-resized to 500px * 500px max, jpeg only plz.',
                null=True,
                upload_to=dnd.models.Race.image_filename,
            ),
        ),
    ]
