from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers, status
from rest_framework.response import Response

from apps.core.apis import BaseAPIView
from apps.core.pagination import DefaultPagination
from apps.accounts.permissions import IsManager, IsEmployee

from apps.payments.models import Payment ,PaymentCorrection
from apps.payments.selectors import (payment_list, trainee_payment_list,payment_correction_history,payment_summary)

from apps.trainees.models import Trainee

from apps.payments.services import correct_payment
from decimal import Decimal

class PaymentListOutputSerializer(serializers.ModelSerializer):
    trainee_id = serializers.IntegerField(
        source="subscription.trainee_id", read_only=True
    )
    trainee_name = serializers.CharField(
        source="subscription.trainee.user.full_name",
        read_only=True,
    )
    subscription_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "trainee_id",
            "trainee_name",
            "subscription_id",
            "amount",
            "payment_date",
        ]


class TraineePaymentOutputSerializer(serializers.ModelSerializer):
    subscription_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "subscription_id",
            "amount",
            "payment_date",
        ]

class PaymentCorrectionOutputSerializer(serializers.ModelSerializer):
    payment_id = serializers.IntegerField(read_only=True)
    employee_id = serializers.IntegerField(read_only=True)
    class Meta:
        model = PaymentCorrection
        fields = [
            "id",
            "payment_id",
            "employee_id",
            "old_amount",
            "new_amount",
            "old_payment_date",
            "new_payment_date",
            "corrected_at",
        ]

class PaymentSummaryQuerySerializer(serializers.Serializer):
    from_date = serializers.DateField(required=True)
    to_date = serializers.DateField(required=True)

    def validate(self, attrs):
        if attrs["from_date"] > attrs["to_date"]:
            raise serializers.ValidationError(
                "from_date cannot be later than to_date."
            )

        return attrs
class PaymentCorrectionInputSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
       min_value=Decimal("0.01"),
    )
    payment_date = serializers.DateTimeField(required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "At least one field must be provided for correction."
            )

        return attrs


class PaymentCorrectionAPIView(BaseAPIView):
    permission_classes = [IsEmployee]

    def patch(self, request, trainee_id, payment_id):
        serializer = PaymentCorrectionInputSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid payment correction data.",
                        "details": serializer.errors,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            payment, correction = correct_payment(
                trainee_id=trainee_id,
                payment_id=payment_id,
                employee=request.user,
                **serializer.validated_data,
            )

        except Payment.DoesNotExist:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Payment not found for this trainee.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except DjangoValidationError as exc:
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Payment correction validation failed.",
                        "details": exc.messages,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "data": {
                    "payment": TraineePaymentOutputSerializer(payment).data,
                    "correction": {
                        "id": correction.id,
                        "old_amount": correction.old_amount,
                        "new_amount": correction.new_amount,
                        "old_payment_date": correction.old_payment_date,
                        "new_payment_date": correction.new_payment_date,
                        "corrected_at": correction.corrected_at,
                        "employee_id": correction.employee_id,
                    },
                },
                "meta": {
                    "request_id": request.request_id,
                },
            },
            status=status.HTTP_200_OK,
        )


class PaymentListQuerySerializer(serializers.Serializer):
    from_date = serializers.DateField(required=False)
    to_date = serializers.DateField(required=False)
    trainee_id = serializers.IntegerField(required=False, min_value=1)

    def validate(self, attrs):
        from_date = attrs.get("from_date")
        to_date = attrs.get("to_date")
        if from_date and to_date and from_date > to_date:
            raise serializers.ValidationError("from_date cannot be later than to_date.")
        return attrs


class PaymentListAPIView(BaseAPIView):
    permission_classes = [IsManager]
    pagination_class = DefaultPagination

    def get(self, request):
        serializer = PaymentListQuerySerializer(data=request.query_params)

        if not serializer.is_valid():
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid payment filters.",
                        "details": serializer.errors,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        filters = serializer.validated_data
        queryset = payment_list(**filters)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)

        output_serializer = PaymentListOutputSerializer(page, many=True)
        return paginator.get_paginated_response(output_serializer.data)


class TraineePaymentHistoryQuerySerializer(serializers.Serializer):
    from_date = serializers.DateField(required=False)
    to_date = serializers.DateField(required=False)

    def validate(self, attrs):
        from_date = attrs.get("from_date")
        to_date = attrs.get("to_date")

        if from_date and to_date and from_date > to_date:
            raise serializers.ValidationError("from_date cannot be later than to_date.")

        return attrs


class TraineePaymentHistoryAPIView(BaseAPIView):
    pagination_class = DefaultPagination

    def get(self, request, trainee_id):
        User = get_user_model()
        user = request.user

        if user.role not in [User.Role.MANAGER, User.Role.EMPLOYEE, User.Role.TRAINEE]:
            return Response(
                {
                    "error": {
                        "code": "FORBIDDEN",
                        "message": "You do not have permission to access payment history.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        if not Trainee.objects.filter(id=trainee_id).exists():
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainee not found.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if user.role == User.Role.TRAINEE:
            trainee_profile = getattr(user, "trainee_profile", None)

            if trainee_profile is None or trainee_profile.id != trainee_id:
                return Response(
                    {
                        "error": {
                            "code": "NOT_FOUND",
                            "message": "Trainee not found.",
                            "details": [],
                        },
                        "meta": {
                            "request_id": request.request_id,
                        },
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )

        serializer = TraineePaymentHistoryQuerySerializer(data=request.query_params)
        if not serializer.is_valid():
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid payment filters.",
                        "details": serializer.errors,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        filters = serializer.validated_data

        queryset = trainee_payment_list(trainee_id=trainee_id, **filters)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        output_serializer = TraineePaymentOutputSerializer(page, many=True)
        return paginator.get_paginated_response(output_serializer.data)


class PaymentCorrectionHistoryAPIView(BaseAPIView):
    permission_classes = [IsManager]
    pagination_class = DefaultPagination

    def get(self, request, payment_id):
        if not Payment.objects.filter(id=payment_id).exists():
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Payment not found.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        queryset = payment_correction_history(payment_id=payment_id)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)

        output_serializer = PaymentCorrectionOutputSerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(output_serializer.data)

class PaymentSummaryAPIView(BaseAPIView):
    permission_classes = [IsManager]

    def get(self, request):
        serializer = PaymentSummaryQuerySerializer(
            data=request.query_params
        )

        if not serializer.is_valid():
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid date range.",
                        "details": serializer.errors,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        filters = serializer.validated_data

        summary, monthly_totals = payment_summary(**filters)

        total_amount = summary["total_amount"] or Decimal("0.00")

        monthly_data = [
            {
                "month": item["month"].strftime("%Y-%m"),
                "total_amount": format(item["total_amount"], ".2f"),
                "payment_count": item["payment_count"],
            }
            for item in monthly_totals
        ]

        return Response(
            {
                "data": {
                    "from_date": filters["from_date"],
                    "to_date": filters["to_date"],
                    "total_amount": format(total_amount, ".2f"),
                    "payment_count": summary["payment_count"],
                    "monthly_totals": monthly_data,
                }
            },
            status=status.HTTP_200_OK,
        )