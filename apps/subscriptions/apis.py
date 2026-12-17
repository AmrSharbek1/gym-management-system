from decimal import Decimal

from rest_framework import serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.fields import empty
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.pagination import DefaultPagination
from apps.trainees.permissions import HasAnyRole, IsManager

from .exceptions import DuplicateSubscriptionTypeNameError
from .models import Subscription, SubscriptionType
from .selectors import (
    get_subscription_type_by_id,
    get_subscription_types,
    get_subscriptions,
)
from .services import create_subscription_type, update_subscription_type


class IsManagerOrEmployee(HasAnyRole):
    allowed_roles = ("MANAGER", "EMPLOYEE")




def _error_response(code, message, http_status, details=None):
    return Response(
        {
            "error": {
                "code": code,
                "message": message,
                "details": [] if details is None else details,
            }
        },
        status=http_status,
    )


def _validation_error_response(message, details=None):
    return _error_response(
        "VALIDATION_ERROR",
        message,
        status.HTTP_400_BAD_REQUEST,
        details,
    )


def _invalid_pagination_response():
    return _validation_error_response("Invalid pagination parameters.")


def _duplicate_name_response():
    return _error_response(
        "DUPLICATE_RESOURCE",
        "Subscription type name already exists.",
        status.HTTP_409_CONFLICT,
    )




class IsActiveBooleanField(serializers.BooleanField):
    default_empty_html = empty

    default_error_messages = {
        "invalid": "Must be either 'true' or 'false'."
    }

    def to_internal_value(self, data):
        if (
            not isinstance(data, str)
            or data.strip().lower() not in ("true", "false")
        ):
            self.fail("invalid")

        return super().to_internal_value(data.strip().lower())



class SubscriptionTypeListQuerySerializer(serializers.Serializer):
    is_active = IsActiveBooleanField(
        required=False,
        error_messages={"invalid": "is_active must be true or false."},
    )
    search = serializers.CharField(
        required=False,
        allow_blank=True,
    )


class SubscriptionListQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=Subscription.Status.choices,
        required=False,
    )

    trainee_id = serializers.IntegerField(
        required=False,
        min_value=1,
    )

    from_date = serializers.DateField(
        required=False,
    )

    to_date = serializers.DateField(
        required=False,
    )

    def validate(self, attrs):
        from_date = attrs.get("from_date")
        to_date = attrs.get("to_date")

        if from_date and to_date and from_date > to_date:
            raise serializers.ValidationError(
                "from_date must be earlier than or equal to to_date."
            )

        return attrs




class SubscriptionTypeCreateSerializer(serializers.ModelSerializer):
    name = serializers.CharField(
        max_length=100,
        validators=[],
    )

    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )

    class Meta:
        model = SubscriptionType
        fields = [
            "name",
            "duration_months",
            "price",
        ]


class SubscriptionTypeUpdateSerializer(serializers.ModelSerializer):
    name = serializers.CharField(
        max_length=100,
        required=False,
        validators=[],
    )

    duration_months = serializers.IntegerField(
        required=False,
    )

    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
        required=False,
    )

    is_active = serializers.BooleanField(
        required=False,
    )

    class Meta:
        model = SubscriptionType
        fields = [
            "name",
            "duration_months",
            "price",
            "is_active",
        ]

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "At least one field must be provided."
            )

        return attrs

    def validate_duration_months(self, value):
        if value not in (1, 3, 6, 12):
            raise serializers.ValidationError(
                "Duration must be one of: 1, 3, 6, or 12 months."
            )

        return value




class SubscriptionTypeListSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionType
        fields = [
            "id",
            "name",
            "duration_months",
            "price",
            "is_active",
            "created_at",
            "updated_at",
        ]


class SubscriptionTypeUpdateResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionType
        fields = [
            "id",
            "name",
            "duration_months",
            "price",
            "is_active",
            "updated_at",
        ]


class SubscriptionListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = [
            "id",
            "trainee_id",
            "type_name",
            "duration_months",
            "price",
            "start_date",
            "end_date",
            "status",
        ]




class SubscriptionListAPIView(APIView):
    permission_classes = [IsManager]

    def get(self, request: Request):
        query_serializer = SubscriptionListQuerySerializer(
            data=request.query_params
        )

        if not query_serializer.is_valid():
            return _validation_error_response(
                "Invalid query parameters.",
                query_serializer.errors,
            )

        filters = query_serializer.validated_data

        subscriptions = get_subscriptions(
            status=filters.get("status"),
            trainee_id=filters.get("trainee_id"),
            from_date=filters.get("from_date"),
            to_date=filters.get("to_date"),
        )

        paginator = DefaultPagination()

        try:
            page = paginator.paginate_queryset(
                subscriptions,
                request,
                view=self,
            )
        except NotFound:
            return _invalid_pagination_response()

        serializer = SubscriptionListSerializer(page, many=True)

        return paginator.get_paginated_response(serializer.data)




class SubscriptionTypeListAPIView(APIView):

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsManager()]

        return [IsManagerOrEmployee()]

    def get(self, request: Request):
        query_serializer = SubscriptionTypeListQuerySerializer(
            data=request.query_params
        )

        if not query_serializer.is_valid():
            return _validation_error_response(
                "Invalid query parameters.",
                query_serializer.errors,
            )

        filters = query_serializer.validated_data

        subscription_types = get_subscription_types(
            is_active=filters.get("is_active"),
            search=filters.get("search"),
        )

        paginator = DefaultPagination()

        try:
            page = paginator.paginate_queryset(
                subscription_types,
                request,
                view=self,
            )
        except NotFound:
            return _invalid_pagination_response()

        serializer = SubscriptionTypeListSerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(serializer.data)

    def post(self, request: Request):
        serializer = SubscriptionTypeCreateSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return _validation_error_response(
                "Invalid input data.",
                serializer.errors,
            )

        try:
            subscription_type = create_subscription_type(
                **serializer.validated_data
            )

        except DuplicateSubscriptionTypeNameError:
            return _duplicate_name_response()

        response_serializer = SubscriptionTypeListSerializer(
            subscription_type
        )

        return Response(
            {"data": response_serializer.data},
            status=status.HTTP_201_CREATED,
        )




class SubscriptionTypeDetailAPIView(APIView):
    permission_classes = [IsManager]

    def patch(self, request: Request, subscription_type_id: int):
        subscription_type = get_subscription_type_by_id(
            subscription_type_id
        )

        if subscription_type is None:
            return _error_response(
                "NOT_FOUND",
                "Subscription type not found.",
                status.HTTP_404_NOT_FOUND,
            )

        serializer = SubscriptionTypeUpdateSerializer(
            data=request.data,
            partial=True,
        )

        if not serializer.is_valid():
            return _validation_error_response(
                "Invalid input data.",
                serializer.errors,
            )

        try:
            subscription_type = update_subscription_type(
                subscription_type=subscription_type,
                data=serializer.validated_data,
            )

        except DuplicateSubscriptionTypeNameError:
            return _duplicate_name_response()

        response_serializer = SubscriptionTypeUpdateResponseSerializer(
            subscription_type
        )

        return Response(
            {"data": response_serializer.data},
            status=status.HTTP_200_OK,
        )