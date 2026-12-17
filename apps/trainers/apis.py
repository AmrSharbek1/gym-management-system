import logging

from django.core.exceptions import ValidationError
from rest_framework import exceptions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.pagination import DefaultPagination
from .exceptions import DuplicateResource, StateConflict
from .permissions import HasRequiredRole

logger = logging.getLogger(__name__)


class PaginationSerializer(serializers.Serializer):
    page = serializers.IntegerField(min_value=1, required=False)
    page_size = serializers.IntegerField(min_value=1, max_value=100, required=False)


class DomainAPIView(APIView):
    permission_classes = [HasRequiredRole]

    def paginate(self, queryset, serializer_class):
        pagination = DefaultPagination()
        page = pagination.paginate_queryset(queryset, self.request, view=self)
        return pagination.get_paginated_response(serializer_class(page, many=True).data)

    def handle_exception(self, exc):
        if isinstance(exc, ValidationError):
            exc = exceptions.ValidationError(getattr(exc, "message_dict", exc.messages))
        if isinstance(exc, StateConflict):
            code = (
                "DUPLICATE_RESOURCE"
                if isinstance(exc, DuplicateResource)
                else "STATE_CONFLICT"
            )
            response = Response({"detail": str(exc)}, status=409)
        else:
            try:
                response = super().handle_exception(exc)
            except Exception:
                logger.exception("Request failed")
                response = Response({"detail": "Operation failed."}, status=500)
            code = {
                400: "VALIDATION_ERROR",
                401: "UNAUTHENTICATED",
                403: "FORBIDDEN",
                404: "NOT_FOUND",
                500: "INTERNAL_ERROR",
            }.get(response.status_code, "REQUEST_ERROR")
        data = response.data
        meta = data.pop("meta", {}) if isinstance(data, dict) else {}
        message = (
            data.pop("detail", "Invalid request.")
            if isinstance(data, dict)
            else "Invalid request."
        )
        response.data = {
            "error": {"code": code, "message": message, "details": data or []}
        }
        if meta:
            response.data["meta"] = meta
        return response
