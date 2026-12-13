from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="audit_logs",
    )
    entity_type = models.CharField(max_length=100)
    entity_id = models.PositiveBigIntegerField()
    action = models.CharField(max_length=50)
    details = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.user_id} - {self.action} - {self.entity_type}:{self.entity_id}"
