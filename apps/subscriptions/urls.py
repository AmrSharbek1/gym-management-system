from django.urls import path

from .apis import (
    SubscriptionListAPIView,
    SubscriptionTypeDetailAPIView,
    SubscriptionTypeListAPIView,
)

urlpatterns = [

    path(
        "subscription-types",
        SubscriptionTypeListAPIView.as_view(),
        name="subscription-type-list",
    ),

    path(
        "subscription-types/<int:subscription_type_id>",
        SubscriptionTypeDetailAPIView.as_view(),
        name="subscription-type-detail",
    ),


    path(
        "subscriptions",
        SubscriptionListAPIView.as_view(),
        name="subscription-list",
    ),
]