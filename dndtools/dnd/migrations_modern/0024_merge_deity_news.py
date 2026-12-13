"""Join independent catalog and news migrations in the shared checkout."""
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('dnd', '0022_news_featured_image'), ('dnd', '0023_deity_catalog')]
    operations = []
