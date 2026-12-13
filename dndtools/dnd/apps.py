from django.apps import AppConfig


class DndConfig(AppConfig):
    name = 'dnd'

    def ready(self):
        from dnd import news_signals  # noqa: F401
