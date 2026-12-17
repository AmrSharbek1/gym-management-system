from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.core.apis import BaseAPIView
from apps.core.pagination import DefaultPagination


from .permissions import IsTrainer, IsTrainerOrTrainee
from .selectors import current_training_program_get, training_program_list
from .serializers import (
    CurrentTrainingProgramSerializer,
    TrainingProgramCreatedSerializer,
    TrainingProgramFilterSerializer,
    TrainingProgramInputSerializer,
    TrainingProgramOutputSerializer,
)

from .services import training_program_create

class TrainingProgramListCreateAPIView(BaseAPIView):
    pagination_class = DefaultPagination

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsTrainer()]
        return [IsAuthenticated(), IsTrainerOrTrainee()]

    def get(self, request, trainee_id):
        filters_serializer = TrainingProgramFilterSerializer(data=request.query_params)
        if not filters_serializer.is_valid():
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid request data.",
                        "details": filters_serializer.errors,
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            programs = training_program_list(
                actor=request.user,
                trainee_id=trainee_id,
                is_current=filters_serializer.validated_data.get("is_current"),
            )
        except Http404:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainee not found.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(programs, request, view=self)
        serializer = TrainingProgramOutputSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request, trainee_id):
        input_serializer = TrainingProgramInputSerializer(data=request.data)
        if not input_serializer.is_valid():
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid request data.",
                        "details": input_serializer.errors,
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            program = training_program_create(
                actor=request.user,
                trainee_id=trainee_id,
                **input_serializer.validated_data
            )
        except Http404:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainee not found.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        except DjangoValidationError as error:
            if getattr(error, "code", None) == "state_conflict":
                return Response(
                    {
                        "error": {
                            "code": "STATE_CONFLICT",
                            "message": error.messages[0],
                            "details": [],
                        },
                        "meta": {"request_id": request.request_id},
                    },
                    status=status.HTTP_409_CONFLICT,
                )  
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid request data.",
                        "details": getattr(error, "message_dict", error.messages),
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        except PermissionDenied:
            raise
        except Exception:
            return Response(
                {
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": "Training program creation failed.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {"data": TrainingProgramCreatedSerializer(program).data},
            status=status.HTTP_201_CREATED,
        )


class CurrentTrainingProgramAPIView(BaseAPIView):
    permission_classes = [IsAuthenticated, IsTrainerOrTrainee]

    def get(self, request, trainee_id):
        try:
            program = current_training_program_get(
                actor=request.user, trainee_id=trainee_id
            )
        except Http404:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Current training program not found.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response({"data": CurrentTrainingProgramSerializer(program).data})
                                                                                          