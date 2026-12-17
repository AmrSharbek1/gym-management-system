from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from apps.payments.models import Payment, PaymentCorrection
def payment_list(*,from_date = None , to_date = None , trainee_id=None):
    payments = Payment.objects.select_related(
        'subscription',
        'subscription__trainee',
        'subscription__trainee__user',
    )
    if from_date:
        payments = payments.filter(payment_date__date__gte = from_date)
    if to_date :
        payments = payments.filter(payment_date__date__lte = to_date)
    if trainee_id :
        payments = payments.filter(subscription__trainee_id=trainee_id)
    return payments

def trainee_payment_list(*, trainee_id, from_date=None, to_date=None):
    payments = Payment.objects.select_related(
        "subscription",
    )

    payments = payments.filter(subscription__trainee_id=trainee_id)

    if from_date:
        payments = payments.filter(payment_date__date__gte=from_date)

    if to_date:
        payments = payments.filter(payment_date__date__lte=to_date)

    return payments

def payment_correction_history(*, payment_id):
    return (
        PaymentCorrection.objects
        .filter(payment_id=payment_id)
        .order_by("corrected_at", "id")
    )

def payment_summary(*, from_date, to_date):
    payments = Payment.objects.filter(
        payment_date__date__gte=from_date,
        payment_date__date__lte=to_date,
    )

    summary = payments.aggregate(
        total_amount=Sum("amount"),
        payment_count=Count("id"),
    )

    monthly_totals = (
        payments
        .annotate(month=TruncMonth("payment_date"))
        .values("month")
        .annotate(
            total_amount=Sum("amount"),
            payment_count=Count("id"),
        )
        .order_by("month")
    )

    return summary, monthly_totals