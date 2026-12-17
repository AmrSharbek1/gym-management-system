from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.core.apis import BaseAPIView
from apps.core.pagination import DefaultPagination
from apps.trainers.exceptions import (
    StateConflict,
    error_response,
    not_found,
    state_conflict,
    validation_error,
)
from apps.trainers.pagination import get_paginated_response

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
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsTrainer()]
        return [IsAuthenticated(), IsTrainerOrTrainee()]

    def get(self, request, trainee_id):
        filters_serializer = TrainingProgramFilterSerializer(data=request.query_params)
        if not filters_serializer.is_valid():
            return validation_error(request, filters_serializer.errors)
        try:
            programs = training_program_list(
                actor=request.user,
                trainee_id=trainee_id,
                is_current=filters_serializer.validated_data.get("is_current"),
            )
        except Http404:
            return not_found(request, "Trainee not found.")
        return get_paginated_response(
            pagination_class=DefaultPagination,
            serializer_class=TrainingProgramOutputSerializer,
            queryset=programs,
            request=request,
            view=self,
        )            
    def post(self, request, trainee_id):
        input_serializer = TrainingProgramInputSerializer(data=request.data)
        if not input_serializer.is_valid():
            return validation_error(request, input_serializer.errors)
        try:
            program = training_program_create(
                actor=request.user,
                trainee_id=trainee_id,
                **input_serializer.validated_data
            )    
        except Http404:
            return not_found(request, "Trainee not found.")
        except StateConflict as error:
            return state_conflict(request, error)
        except DjangoValidationError as error:
            return validation_error(
                request, getattr(error, "message_dict", error.messages)
            )
        except Exception:
            return error_response(
                request,
                "INTERNAL_ERROR",
                "Training program creation failed.",
                status.HTTP_500_INTERNAL_SERVER_ERROR,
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
            return not_found(request, "Current training program not found.")
        return Response({"data": CurrentTrainingProgramSerializer(program).data})
                