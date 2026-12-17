from django.urls import path

from apps.payments.apis import (
    PaymentListAPIView,
    PaymentCorrectionHistoryAPIView,
    PaymentSummaryAPIView,
)

urlpatterns = [
    path("", PaymentListAPIView.as_view(), name="payment-list"),

    path(
        "summary/",
        PaymentSummaryAPIView.as_view(),
        name="payment-summary",
    ),

    path(
        "<int:payment_id>/corrections/",
        PaymentCorrectionHistoryAPIView.as_view(),
        name="payment-correction-history",
    ),
]