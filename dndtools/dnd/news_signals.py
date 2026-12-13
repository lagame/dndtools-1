from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from dnd.models import NewsEntry
from dnd.news_images import delete_unused_news_image


@receiver(post_delete, sender=NewsEntry)
def remove_news_thumbnail(sender, instance, **kwargs):
    name = instance.featured_image.name
    if name:
        transaction.on_commit(lambda: delete_unused_news_image(name))
