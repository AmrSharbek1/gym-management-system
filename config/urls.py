from django.contrib import admin
from django.urls import include, path
from apps.payments.apis import (
    TraineePaymentHistoryAPIView,
    PaymentCorrectionAPIView,
)
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/", include("apps.accounts.auth_urls")),
    path("api/v1/", include("apps.accounts.urls")),
    path(
    "api/v1/trainees/<int:trainee_id>/payments/<int:payment_id>/",
    PaymentCorrectionAPIView.as_view(),
    name="payment-correction",
),
    path("api/v1/trainees/", include("apps.trainees.urls")),
    path(
        "api/v1/trainees/<int:trainee_id>/payments/",
        TraineePaymentHistoryAPIView.as_view(),
        name="trainee-payment-history",
    ),
    path("api/v1/", include("apps.trainers.urls")),    
    path("api/v1/", include("apps.subscriptions.urls")),
    path("api/v1/payments/", include("apps.payments.urls")),
    path("api/v1/", include("apps.training_programs.urls")),
]
