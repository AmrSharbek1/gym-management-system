from rest_framework import status
from rest_framework.response import Response


class StateConflict(Exception):
    pass


def error_response(request, code, message, status_code, details=None):
    return Response(
        {
            "error": {
                "code": code,
                "message": message,
                "details": details or [],
            },
            "meta": {"request_id": request.request_id},
        },
        status=status_code,
    )
def validation_error(request, details):
    return error_response(
        request,
        "VALIDATION_ERROR",
        "Invalid request data.",
        status.HTTP_400_BAD_REQUEST,
        details,
    )


def not_found(request, message):
    return error_response(request, "NOT_FOUND", message, status.HTTP_404_NOT_FOUND)


def state_conflict(request, error):
    return error_response(
        request, "STATE_CONFLICT", str(error), status.HTTP_409_CONFLICT
    )


def duplicate_resource(request, details=None):
    return error_response(
        request,
        "DUPLICATE_RESOURCE",
        "Email or phone number is already in use.",
        status.HTTP_409_CONFLICT,
        details,
    )
