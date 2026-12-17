from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

class Trainer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="trainer_profile",
    )
    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.user.full_name
class TrainerAssignment(models.Model):
    trainee = models.ForeignKey(
        "trainees.Trainee",
        on_delete=models.PROTECT,
        related_name="trainer_assignments",
    )
    trainer = models.ForeignKey(
        Trainer,
        on_delete=models.PROTECT,
        related_name="trainee_assignments",
    )
    assigned_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-assigned_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["trainee"],
                condition=Q(ended_at__isnull=True),
                name="one_current_trainer_assignment_per_trainee",
            ),
        ]
    def __str__(self):
        return f"{self.trainee_id} -> {self.trainer_id}"
class TrainerDeactivationRequest(models.Model):
    trainer = models.ForeignKey(
        Trainer, on_delete=models.PROTECT, related_name="deactivation_requests"
    )
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    requested_at = models.DateTimeField(auto_now_add=True)
    assignment_ids = models.JSONField(default=list)
    completed_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["trainer"],
                condition=Q(completed_at__isnull=True),
                name="one_pending_request_per_trainer",
            )
        ]
