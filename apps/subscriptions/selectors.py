from .models import SubscriptionType


def get_subscription_types(is_active=None, search=None):
    subscription_types = SubscriptionType.objects.all()

    if is_active is not None:
        subscription_types = subscription_types.filter(is_active=is_active)

    if search and search.strip():
        subscription_types = subscription_types.filter(
            name__icontains=search.strip()
        )

    return subscription_types

def get_subscription_type_by_id(subscription_type_id):
    return SubscriptionType.objects.filter(
        id=subscription_type_id
    ).first()