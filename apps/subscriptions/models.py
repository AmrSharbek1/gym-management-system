
from django.db import models
from django.db.models import Q


def positive_price_constraint(name):
    return models.CheckConstraint(
        condition=Q(price__gt=0),
        name=name,
    )

def duration_months_constraint(name):
    return models.CheckConstraint(
        condition=Q(duration_months__in=[1, 3, 6, 12]),
        name=name,
    )

class SubscriptionType(models.Model):
    class Duration(models.IntegerChoices):
        ONE_MONTH = 1, "1 month"
        THREE_MONTHS = 3, "3 months"
        SIX_MONTHS = 6, "6 months"
        TWELVE_MONTHS = 12, "12 months"

    name = models.CharField(max_length=100, unique=True)
    duration_months = models.PositiveSmallIntegerField(
        choices=Duration.choices
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            positive_price_constraint("subscription_type_price_gt_zero"),
            duration_months_constraint("subscription_type_valid_duration"),
        ]

    def __str__(self):
        return self.name


class Subscription(models.Model):
    class Status(models.TextChoices):
        UPCOMING = "UPCOMING", "Upcoming"
        ACTIVE = "ACTIVE", "Active"
        EXPIRED = "EXPIRED", "Expired"

    trainee = models.ForeignKey(
        "trainees.Trainee",
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )
    subscription_type = models.ForeignKey(
        SubscriptionType,
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )

    # Snapshots preserve the commercial terms at the time of registration.
    type_name = models.CharField(max_length=100)
    duration_months = models.PositiveSmallIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date", "-id"]
        constraints = [
            positive_price_constraint("subscription_snapshot_price_gt_zero"),
            duration_months_constraint("subscription_valid_duration"),

            models.CheckConstraint(
                condition=Q(status__in=["UPCOMING", "ACTIVE", "EXPIRED"]),
                name="subscription_valid_status",
            ),
            models.CheckConstraint(
                condition=Q(end_date__gt=models.F("start_date")),
                name="subscription_end_after_start",
            ),
            models.UniqueConstraint(
                fields=["trainee"],
                condition=Q(status="UPCOMING"),
                name="one_upcoming_subscription_per_trainee",
            ),
        ]

    def __str__(self):
        return f"{self.trainee_id} - {self.type_name} ({self.status})"
