from django.urls import path

from apps.trainees.apis import (
    TraineeRegistrationAPIView,
    TraineeDetailAPIView,
    TraineeOwnProfileAPIView,
    TraineeDeactivateAPIView,
    TraineeReactivateAPIView,
    TraineePasswordResetAPIView,
    TraineeSubscriptionHistoryAPIView,
)

urlpatterns = [
    path("", TraineeRegistrationAPIView.as_view(), name="trainee-list-register"),
    path("me", TraineeOwnProfileAPIView.as_view(), name="trainee-own-profile"),
    path(
        "<int:trainee_id>/deactivation",
        TraineeDeactivateAPIView.as_view(),
        name="trainee-deactivation",
    ),
    path(
        "<int:trainee_id>/reactivation",
        TraineeReactivateAPIView.as_view(),
        name="trainee-reactivation",
    ),
    path(
        "<int:trainee_id>",
        TraineeDetailAPIView.as_view(),
        name="trainee-detail",
    ),
    path(
        "<int:trainee_id>/password-reset",
        TraineePasswordResetAPIView.as_view(),
        name="trainee-password-reset",
    ),
    path(
        "<int:trainee_id>/subscriptions",
        TraineeSubscriptionHistoryAPIView.as_view(),
        name="trainee-subscription-history",
    ),
]