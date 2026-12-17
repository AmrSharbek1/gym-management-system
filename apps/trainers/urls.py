from django.urls import path

from apps.trainers import apis

urlpatterns = [
    path("trainers", apis.TrainerListCreateAPIView.as_view(), name="trainer-list"),
    path(
        "trainers/<int:trainer_id>",
        apis.TrainerDetailAPIView.as_view(),
        name="trainer-detail",
    ),
    path(
        "trainers/me/summary",
        apis.TrainerSummaryAPIView.as_view(),
        name="trainer-summary",
    ),
]
