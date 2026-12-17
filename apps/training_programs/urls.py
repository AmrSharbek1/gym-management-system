from django.urls import path

from apps.training_programs import apis

urlpatterns = [
    path(
        "trainees/<int:trainee_id>/training-programs",
        apis.TrainingProgramListCreateAPIView.as_view(),
        name="training-program-list",
    ),
    path(
        "trainees/<int:trainee_id>/training-programs/current",
        apis.CurrentTrainingProgramAPIView.as_view(),
        name="training-program-current",
    ),
]
