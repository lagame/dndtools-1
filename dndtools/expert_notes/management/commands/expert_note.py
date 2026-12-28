import json
import sys

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from dnd.editorial import owner
from expert_notes.service import save_note


class Command(BaseCommand):
    help = 'Save an explicitly reviewed expert note from JSON stdin; no implicit seed.'

    def handle(self, *args, **options):
        try:
            actor = next(u for u in User.objects.filter(is_active=True, is_superuser=True) if owner(u))
            result = save_note(actor, json.load(sys.stdin))
        except Exception as error:
            raise CommandError('Expert note refused (%s).' % type(error).__name__) from None
        self.stdout.write(json.dumps(result, ensure_ascii=False))
