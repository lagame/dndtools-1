from django.db import models


class ExpertNote(models.Model):
    resource = models.CharField(max_length=64)
    target_pk = models.PositiveIntegerField()
    locale = models.CharField(max_length=8, default='pt-br')
    content = models.JSONField(default=dict)
    status = models.CharField(max_length=16, default='draft')
    source_digest = models.CharField(max_length=64)
    revision = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=['resource', 'target_pk', 'locale', 'status'], name='expert_notes_record_idx')]


class ExpertNoteOperation(models.Model):
    id = models.UUIDField(primary_key=True, editable=False)
    note = models.ForeignKey(ExpertNote, on_delete=models.PROTECT)
    actor_id = models.PositiveIntegerField()
    actor = models.CharField(max_length=64)
    request_digest = models.CharField(max_length=64)
    before = models.JSONField(null=True)
    after = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
