from django.db import transaction
from apps.payments.models import Payment, PaymentCorrection
from django.core.exceptions import ValidationError
@transaction.atomic
def correct_payment(*, trainee_id, payment_id, employee, amount=None, payment_date=None):
    payment = (
    Payment.objects
    .select_for_update()
    .select_related("subscription")
    .filter(
        id=payment_id,
        subscription__trainee_id=trainee_id,
    )
    .first()
)
    if payment is None:
        raise Payment.DoesNotExist("Payment not found for this trainee.")

    if amount is None and payment_date is None:
        raise ValidationError("At least one field must be provided for correction.")

    if amount is not None and amount <= 0:
        raise ValidationError("Payment amount must be greater than zero.")

    if amount is not None and amount != payment.subscription.price:
        raise ValidationError(
        "Corrected amount must equal the subscription's original price."
    )
    old_amount = payment.amount if amount is not None else None
    old_payment_date = payment.payment_date if payment_date is not None else None
    if amount is not None:
        payment.amount = amount

    if payment_date is not None:
        payment.payment_date = payment_date

    payment.save(update_fields=["amount", "payment_date", "updated_at"])

    correction = PaymentCorrection.objects.create(
    payment=payment,
    employee=employee,
    old_amount=old_amount,
    new_amount=payment.amount if amount is not None else None,
    old_payment_date=old_payment_date,
    new_payment_date=payment.payment_date if payment_date is not None else None,
)
    return payment, correction