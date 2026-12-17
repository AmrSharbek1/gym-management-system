from .models import Subscription, SubscriptionType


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

def get_subscriptions(
    status=None,
    trainee_id=None,
    from_date=None,
    to_date=None,
):
    subscriptions = Subscription.objects.all()

    if status:
        subscriptions = subscriptions.filter(status=status)

    if trainee_id is not None:
        subscriptions = subscriptions.filter(trainee_id=trainee_id)

    if from_date:
        subscriptions = subscriptions.filter(end_date__gte=from_date)

    if to_date:
        subscriptions = subscriptions.filter(start_date__lte=to_date)

    return subscriptions