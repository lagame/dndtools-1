from django.db import models


class TranslationWorkItem(models.Model):
    resource = models.CharField(max_length=64)
    target_pk = models.PositiveIntegerField()
    locale = models.CharField(max_length=8, default='pt-br')
    lane = models.CharField(max_length=64)
    generation = models.PositiveIntegerField(default=1)
    expires_at = models.DateTimeField()
    snapshot = models.JSONField(default=dict)
    state = models.CharField(max_length=32, default='reserved')
    candidate_digest = models.CharField(max_length=64, blank=True)
    evidence = models.JSONField(default=dict)
    result = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=('resource', 'target_pk', 'locale'), name='unique_translation_work_item')]
