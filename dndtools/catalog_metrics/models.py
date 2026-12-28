from django.db import models


class CatalogSnapshot(models.Model):
    day = models.DateField()
    scope = models.CharField(max_length=40, default='primary-catalog-v2')
    observed_at = models.DateTimeField()
    totals = models.JSONField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=('day', 'scope'), name='catalog_metrics_day_scope')]
        ordering = ('day',)
