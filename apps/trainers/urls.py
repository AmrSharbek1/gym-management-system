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
    path(
        "trainers/<int:trainer_id>/deactivation-requests",
        apis.TrainerDeactivationAPIView.as_view(),
        name="trainer-deactivation",
    ),
    path(
        "trainers/<int:trainer_id>/trainees",
        apis.AssignedTraineeListAPIView.as_view(),
        name="trainer-trainees",
    ),
    path(
        "trainers/<int:trainer_id>/reassignments",
        apis.TrainerReassignmentAPIView.as_view(),
        name="trainer-reassign",
    ),
    path(
        "trainers/<int:trainer_id>/reactivation",
        apis.TrainerReactivationAPIView.as_view(),
        name="trainer-reactivate",
    ),    
    path(
        "trainees/<int:trainee_id>/trainer-history",
        apis.TrainerHistoryAPIView.as_view(),
        name="trainer-history",
    ),
]

    