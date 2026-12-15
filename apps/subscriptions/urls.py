from django.urls import path

from .apis import SubscriptionTypeListAPIView

urlpatterns = [
    path(
        "subscription-types",
        SubscriptionTypeListAPIView.as_view(),
        name="subscription-type-list",
    ),
]
