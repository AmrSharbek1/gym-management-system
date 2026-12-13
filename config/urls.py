from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/trainees/", include("apps.trainees.urls")),
    path("api/v1/trainers/", include("apps.trainers.urls")),
    path("api/v1/", include("apps.subscriptions.urls")),
    path("api/v1/", include("apps.payments.urls")),
    path("api/v1/", include("apps.training_programs.urls")),
]
