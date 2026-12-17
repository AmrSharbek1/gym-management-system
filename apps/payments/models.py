from django.conf import settings
from django.db import models
from django.db.models import Q


class Payment(models.Model):
    subscription = models.OneToOneField(
        "subscriptions.Subscription",
        on_delete=models.PROTECT,
        related_name="payment",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_payments",
    )

    class Meta:
        ordering = ["-payment_date", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0), name="payment_amount_gt_zero"
            ),
        ]
        indexes = [
            models.Index(fields=["payment_date"], name="payment_date_idx"),
        ]

    def __str__(self):
        return f"Payment #{self.pk} - {self.amount}"


class PaymentCorrection(models.Model):
    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name="corrections",
    )
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="payment_corrections",
    )
    old_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    new_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    old_payment_date = models.DateTimeField(null=True, blank=True)
    new_payment_date = models.DateTimeField(null=True, blank=True)
    corrected_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-corrected_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=(Q(old_amount__isnull=True, new_amount__isnull=True)
                | Q(old_amount__isnull=False, new_amount__isnull=False)),
                name="payment_correction_amount_pair",
            ),
            models.CheckConstraint(
                condition=(Q( old_payment_date__isnull=True, new_payment_date__isnull=True)
                |Q(old_payment_date__isnull=False, new_payment_date__isnull=False)
                ),

                name="payment_correction_date_pair",
            ),
            models.CheckConstraint(
                condition=(
                    Q(old_amount__isnull=False) | Q(old_payment_date__isnull=False)
                ),
                name="payment_correction_has_change",
            ),
            models.CheckConstraint(
                condition=(
                    Q(old_amount__isnull=True)
                    | Q(old_amount__gt=0)
                ),
                name="payment_correction_old_amount_gt_zero",
            ),
            models.CheckConstraint(
                condition=(
                    Q(new_amount__isnull=True)
                    | Q(new_amount__gt=0)
                ),
                name="payment_correction_new_amount_gt_zero",
            ),
        ]

    def __str__(self):
        return f"Correction #{self.pk} for payment {self.payment_id}"
