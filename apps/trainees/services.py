
import calendar
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction , IntegrityError
from django.utils import timezone

from apps.core.models import AuditLog
from apps.payments.models import Payment
from apps.subscriptions.models import Subscription
from apps.subscriptions.selectors import (
    get_subscription_type_by_id,
    get_subscriptions,
)
from apps.trainers.models import TrainerAssignment

from apps.trainees.exceptions import (
    TrainerNotFoundError,
    SubscriptionTypeNotFoundError,
    TrainerInactiveError,
    SubscriptionTypeInactiveError,
    PaymentAmountMismatchError,
    DuplicateResourceError,
    AccountStateConflictError,
    TraineeNotFoundError,
    UpcomingSubscriptionExistsError,
    InvalidRenewalStateError,
)

from .models import Trainee
from .selectors import (
    get_trainer_by_id,
    get_trainee_for_update,
)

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

@transaction.atomic
def renew_trainee_subscription(
    *,
    trainee_id,
    subscription_type_id,
    payment_amount,
):

    trainee = get_trainee_for_update(trainee_id)

    if trainee is None:
        raise TraineeNotFoundError()

    if not trainee.user.is_active:
        raise AccountStateConflictError()


    subscription_type = get_subscription_type_by_id(
        subscription_type_id
    )

    if subscription_type is None:
        raise SubscriptionTypeNotFoundError()

    if not subscription_type.is_active:
        raise SubscriptionTypeInactiveError()


    if payment_amount is None or payment_amount <= 0:
        raise PaymentAmountMismatchError()

    if payment_amount != subscription_type.price:
        raise PaymentAmountMismatchError()


    subscriptions = list(
        get_subscriptions(trainee_id=trainee.id)
    )

    if any(
        subscription.status == Subscription.Status.UPCOMING
        for subscription in subscriptions
    ):
        raise UpcomingSubscriptionExistsError()


    payment_date = timezone.now()
    today = timezone.localdate(payment_date)

    for subscription in subscriptions:
        if (
            subscription.status == Subscription.Status.ACTIVE
            and subscription.end_date < today
        ):
            subscription.status = Subscription.Status.EXPIRED
            subscription.save(update_fields=["status"])


    active_subscriptions = [
        subscription
        for subscription in subscriptions
        if subscription.status == Subscription.Status.ACTIVE
    ]

    if len(active_subscriptions) > 1:
        raise InvalidRenewalStateError()


    if active_subscriptions:
        current_subscription = active_subscriptions[0]

        start_date = (
            current_subscription.end_date + timedelta(days=1)
        )

        status = Subscription.Status.UPCOMING

    else:
        if not subscriptions:
            raise InvalidRenewalStateError()

        if any(
            subscription.status != Subscription.Status.EXPIRED
            for subscription in subscriptions
        ):
            raise InvalidRenewalStateError()

        start_date = today
        status = Subscription.Status.ACTIVE


    end_date = calculate_end_date(
        start_date,
        subscription_type.duration_months,
    )

    subscription = Subscription.objects.create(
        trainee=trainee,
        subscription_type=subscription_type,
        type_name=subscription_type.name,
        duration_months=subscription_type.duration_months,
        price=subscription_type.price,
        start_date=start_date,
        end_date=end_date,
        status=status,
    )


    payment = Payment.objects.create(
        subscription=subscription,
        amount=payment_amount,
        payment_date=payment_date,
    )


    return {
        "subscription": subscription,
        "payment": payment,
    }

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

        try:
            user.save()
        except IntegrityError as e:
            raise DuplicateResourceError() from e

        trainee = Trainee.objects.create(user=user)


        trainer_assignment = TrainerAssignment.objects.create(
            trainee=trainee,
            trainer=trainer,
        )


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



@transaction.atomic
def update_trainee_personal_data(*, trainee_id, **data):
    trainee = get_trainee_for_update(trainee_id)

    if trainee is None:
        raise TraineeNotFoundError()

    user = trainee.user

    for field in ("full_name", "email", "phone"):
        if field in data:
            value = data[field].strip()

            if field == "email":
                value = value.lower()

            setattr(user, field, value)

    try:
        user.full_clean(exclude=["password"])

    except DjangoValidationError as e:
        duplicate_fields = {"email", "phone"}

        if duplicate_fields.intersection(e.message_dict):
            raise DuplicateResourceError() from e

        raise

    try:
        user.save()
    except IntegrityError as e:
        raise DuplicateResourceError() from e

    return trainee

@transaction.atomic
def deactivate_trainee(*, trainee_id, performed_by):
    trainee = get_trainee_for_update(trainee_id)

    if trainee is None:
        raise TraineeNotFoundError()

    user = trainee.user

    if not user.is_active:
        raise AccountStateConflictError()

    user.is_active = False
    user.save(update_fields=["is_active"])

    audit_log = AuditLog.objects.create(
        user=performed_by,
        entity_type="TRAINEE",
        entity_id=trainee.id,
        action="DEACTIVATED",
    )

    return {
        "trainee": trainee,
        "audit_log": audit_log,
    }

@transaction.atomic
def reactivate_trainee(*, trainee_id, performed_by):
    trainee = get_trainee_for_update(trainee_id)

    if trainee is None:
        raise TraineeNotFoundError()

    user = trainee.user

    if user.is_active:
        raise AccountStateConflictError()

    user.is_active = True
    user.save(update_fields=["is_active"])

    audit_log = AuditLog.objects.create(
        user=performed_by,
        entity_type="TRAINEE",
        entity_id=trainee.id,
        action="REACTIVATED",
    )

    return {
        "trainee": trainee,
        "audit_log": audit_log,
    }

@transaction.atomic
def reset_trainee_password(*, trainee_id, new_password):
    trainee = get_trainee_for_update(trainee_id)

    if trainee is None:
        raise TraineeNotFoundError()

    user = trainee.user

    user.set_password(new_password)
    user.save(update_fields=["password"])

    return trainee
