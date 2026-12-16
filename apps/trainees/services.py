import calendar

from apps.core.exceptions import (
    TrainerNotFoundError,
    SubscriptionTypeNotFoundError,
    TrainerInactiveError,
    SubscriptionTypeInactiveError,
    PaymentAmountMismatchError,
    DuplicateResourceError,
)
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.payments.models import Payment
from apps.subscriptions.models import Subscription
from apps.subscriptions.selectors import get_subscription_type_by_id
from apps.trainers.models import TrainerAssignment

from .models import Trainee
from .selectors import get_trainer_by_id


User = get_user_model()


def calculate_end_date(start_date, duration_months):
    total_months = start_date.month + duration_months

    year = start_date.year + (total_months - 1) // 12
    month = (total_months - 1) % 12 + 1

    last_day = calendar.monthrange(year, month)[1]
    day = min(start_date.day, last_day)

    return start_date.replace(
        year=year,
        month=month,
        day=day,
    )


def register_trainee(
    *,
    full_name,
    email,
    phone,
    initial_password,
    trainer_id,
    subscription_type_id,
    payment_amount,
):
    with transaction.atomic():


        trainer = get_trainer_by_id(trainer_id)

        if trainer is None:
            raise TrainerNotFoundError()


        subscription_type = get_subscription_type_by_id(subscription_type_id)

        if subscription_type is None:
            raise SubscriptionTypeNotFoundError()


        if not trainer.user.is_active:
            raise TrainerInactiveError()

        if not subscription_type.is_active:
            raise SubscriptionTypeInactiveError()


        if payment_amount != subscription_type.price:
            raise PaymentAmountMismatchError()

        user = User(
            email=email.strip().lower(),
            full_name=full_name.strip(),
            phone=phone.strip(),
            is_active=True,
            role=User.Role.TRAINEE,
        )

        try:
            user.full_clean(exclude=["password"])

        except DjangoValidationError as e:
            duplicate_fields = {"email", "phone"}

            if duplicate_fields.intersection(e.message_dict):
                raise DuplicateResourceError() from e

            raise

        user.set_password(initial_password)
        user.save()

        trainee = Trainee.objects.create(user=user)


        trainer_assignment = TrainerAssignment.objects.create(
            trainee=trainee,
            trainer=trainer,
        )

        # Calculate subscription dates
        payment_date = timezone.now()
        start_date = timezone.localdate(payment_date)

        end_date = calculate_end_date(
            start_date,
            subscription_type.duration_months,
        )
        subscription = Subscription.objects.create(
            trainee=trainee,
            subscription_type=subscription_type,
            type_name=subscription_type.name,
            duration_months=subscription_type.duration_months,
            price= subscription_type.price,
            end_date=end_date,
            start_date = start_date,
            status=Subscription.Status.ACTIVE,
        )
        payment = Payment.objects.create(
            subscription=subscription,
            amount=payment_amount,
            payment_date=payment_date,
        )
        return {
            "trainee": trainee,
            "trainer_assignment": trainer_assignment,
            "subscription": subscription,
            "payment": payment,
        }
