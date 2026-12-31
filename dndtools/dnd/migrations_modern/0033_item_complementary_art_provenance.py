from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('dnd', '0032_item_fractional_gold_prices')]

    operations = [
        migrations.AddField(
            model_name='item', name='image_provenance',
            field=models.CharField(blank=True, default='', editable=False, max_length=16,
                choices=[('generated', 'AI-generated'), ('commissioned', 'Commissioned'), ('other', 'Other')]),
        ),
        migrations.AddField(
            model_name='item', name='image_credit',
            field=models.CharField(blank=True, default='', editable=False, max_length=255),
        ),
    ]
