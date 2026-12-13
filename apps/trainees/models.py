from django.conf import settings
from django.db import models


class Trainee(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="trainee_profile",
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.user.full_name
