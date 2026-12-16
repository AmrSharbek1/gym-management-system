
from rest_framework import serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.fields import empty

from apps.core.pagination import DefaultPagination
from apps.trainees.permissions import HasAnyRole

from .models import SubscriptionType
from .selectors import get_subscription_types


class IsManagerOrEmployee(HasAnyRole):
    allowed_roles = ("MANAGER", "EMPLOYEE")


class IsActiveBooleanField(serializers.BooleanField):
    default_empty_html = empty

    default_error_messages = {
        "invalid": "Must be either 'true' or 'false'."
    }

    def to_internal_value(self, data):
        if not isinstance(data, str) or data.strip().lower() not in ("true", "false"):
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


class SubscriptionTypeListAPIView(APIView):

    permission_classes = [IsManagerOrEmployee]

    def get(self, request: Request):

        query_serializer = SubscriptionTypeListQuerySerializer(
            data=request.query_params
        )

        if not query_serializer.is_valid():
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid query parameters.",
                        "details": query_serializer.errors,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        filters = query_serializer.validated_data

        subscription_types = get_subscription_types(
            is_active=filters.get("is_active"),
            search=filters.get("search"),
        )

        paginator = DefaultPagination()
        page = paginator.paginate_queryset(
            subscription_types,
            request,
            view=self,
        )

        serializer = SubscriptionTypeListSerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(serializer.data)
