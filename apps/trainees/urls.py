from django.urls import path
from apps.trainees.apis import (
    TraineeRegistrationAPIView,
    TraineeDetailAPIView,
)

urlpatterns = [
    path(
        "",
        TraineeRegistrationAPIView.as_view(),
        name="trainee-list-register",
    ),
    path(
        "<int:trainee_id>",
        TraineeDetailAPIView.as_view(),
        name="trainee-detail",
    ),
]