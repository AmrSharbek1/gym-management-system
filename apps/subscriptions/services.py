
from django.db import IntegrityError, transaction

from .models import SubscriptionType
from .exceptions import DuplicateSubscriptionTypeNameError


def create_subscription_type(*, name, duration_months, price):
    try:
        with transaction.atomic():
            return SubscriptionType.objects.create(
                name=name,
                duration_months=duration_months,
                price=price,
            )

    except IntegrityError as e:
        raise DuplicateSubscriptionTypeNameError() from e
def update_subscription_type(*, subscription_type, data):
    try:
        with transaction.atomic():
            for field, value in data.items():
                setattr(subscription_type, field, value)

            subscription_type.save()

            return subscription_type

    except IntegrityError as e:
        raise DuplicateSubscriptionTypeNameError() from e