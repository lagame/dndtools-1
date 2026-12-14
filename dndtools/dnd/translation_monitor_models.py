"""Private operational reports; never a source of editorial approval."""
from django.db import models


class TranslationWorkerReport(models.Model):
    run_id = models.CharField(max_length=64, unique=True)
    snapshot = models.JSONField(default=dict)
    reported_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-reported_at',)
