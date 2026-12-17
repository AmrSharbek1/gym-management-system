from django.urls import path

from . import views

urlpatterns = [
    path("trainers", views.TrainerListCreateAPIView.as_view(), name="trainer-list"),
    path(
        "trainers/<int:trainer_id>",
        views.TrainerDetailAPIView.as_view(),
        name="trainer-detail",
    ),
    path(
        "trainers/me/summary",
        views.TrainerSummaryAPIView.as_view(),
        name="trainer-summary",
    ),
]
