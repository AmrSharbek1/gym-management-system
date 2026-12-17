from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.accounts.permissions import IsManager
from apps.core.apis import BaseAPIView
from apps.core.pagination import DefaultPagination
from apps.trainers.exceptions import (
    StateConflict,
    duplicate_resource,
    error_response,
    not_found,
    state_conflict,
    validation_error,
)
from . import selectors, services
from .pagination import get_paginated_response
from .permissions import (
    CanListAssignedTrainees,
    CanReadTrainerHistory,
    IsEmployee,
    IsManagerOrEmployee,
    IsTrainer,
)
from .serializers import (
    AssignedTraineeFilterSerializer,
    AssignedTraineeSerializer,
    PaginationSerializer,
    ReassignmentInputSerializer,
    TrainerCreatedSerializer,
    TrainerDetailSerializer,
    TrainerFilterSerializer,
    TrainerHistorySerializer,
    TrainerInputSerializer,
    TrainerOutputSerializer,
    TrainerSummarySerializer,
    TrainerUpdateSerializer,
)
class TrainerListCreateAPIView(BaseAPIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsManager()]
        return [IsAuthenticated(), IsManagerOrEmployee()]
    def get(self, request):
        filters_serializer = TrainerFilterSerializer(data=request.query_params)
        if not filters_serializer.is_valid():
            return validation_error(request, filters_serializer.errors)
        filters = filters_serializer.validated_data
        trainers = selectors.trainer_list(
            search=filters.get("search"), is_active=filters.get("is_active")
        )
        return get_paginated_response(
            pagination_class=DefaultPagination,
            serializer_class=TrainerDetailSerializer,
            queryset=trainers,
            request=request,
            view=self,
        )
    def post(self, request):
        input_serializer = TrainerInputSerializer(data=request.data)
        if not input_serializer.is_valid():
            return validation_error(request, input_serializer.errors)
        try:
            trainer = services.trainer_create(
                actor=request.user, **input_serializer.validated_data
            )            
        except DjangoValidationError as error:
            details = error.message_dict
            if "initial_password" not in details and {"email", "phone"}.intersection(
                details
            ):
                return duplicate_resource(request, details)
            return validation_error(request, details)
        except IntegrityError:
            return duplicate_resource(request)
        return Response(
            {"data": TrainerCreatedSerializer(trainer).data},
            status=status.HTTP_201_CREATED,
        )
class TrainerDetailAPIView(BaseAPIView):
    def get_permissions(self):
        if self.request.method == "PATCH":
            return [IsAuthenticated(), IsManager()]
        return [IsAuthenticated(), IsManagerOrEmployee()]

    def get(self, request, trainer_id):
        trainer = selectors.trainer_get(trainer_id=trainer_id)
        if trainer is None:
            return not_found(request, "Trainer not found.")
        return Response({"data": TrainerDetailSerializer(trainer).data})
    def patch(self, request, trainer_id):
        input_serializer = TrainerUpdateSerializer(data=request.data)
        if not input_serializer.is_valid():
            return validation_error(request, input_serializer.errors)
        try:
            trainer = services.trainer_update(
                actor=request.user,
                trainer_id=trainer_id,
                **input_serializer.validated_data
            )    
        except Http404:
            return not_found(request, "Trainer not found.")
        except DjangoValidationError as error:
            details = error.message_dict
            if "initial_password" not in details and {"email", "phone"}.intersection(
                details
            ):
                return duplicate_resource(request, details)
            return validation_error(request, details)
        except IntegrityError:
            return duplicate_resource(request)
        return Response({"data": TrainerOutputSerializer(trainer).data})
class TrainerSummaryAPIView(BaseAPIView):
    permission_classes = [IsAuthenticated, IsTrainer]

    def get(self, request):
        trainer = selectors.trainer_summary(user=request.user)
        if trainer is None:
            return not_found(request, "Trainer not found.")
        return Response({"data": TrainerSummarySerializer(trainer).data})
class TrainerDeactivationAPIView(BaseAPIView):
    permission_classes = [IsAuthenticated, IsManager]

    def post(self, request, trainer_id):
        try:
            result = services.trainer_deactivation_request(
                actor=request.user, trainer_id=trainer_id
            )
        except Http404:
            return not_found(request, "Trainer not found.")
        except StateConflict as error:
            return state_conflict(request, error)
        return Response({"data": result}, status=status.HTTP_202_ACCEPTED)
class AssignedTraineeListAPIView(BaseAPIView):
    permission_classes = [IsAuthenticated, CanListAssignedTrainees]

    def get(self, request, trainer_id):
        filters_serializer = AssignedTraineeFilterSerializer(data=request.query_params)
        if not filters_serializer.is_valid():
            return validation_error(request, filters_serializer.errors)
        filters = filters_serializer.validated_data
        try:
            trainees = selectors.assigned_trainee_list(
                trainer_id=trainer_id,
                actor=request.user,
                search=filters.get("search"),
                account_is_active=filters.get("account_is_active"),
            )
        except Http404:
            return not_found(request, "Trainer not found.")
        return get_paginated_response(
            pagination_class=DefaultPagination,
            serializer_class=AssignedTraineeSerializer,
            queryset=trainees,
            request=request,
            view=self,
        )
class TrainerReassignmentAPIView(BaseAPIView):
    permission_classes = [IsAuthenticated, IsEmployee]

    def post(self, request, trainer_id):
        input_serializer = ReassignmentInputSerializer(data=request.data)
        if not input_serializer.is_valid():
            return validation_error(request, input_serializer.errors)
        try:
            result = services.trainer_reassign(
                actor=request.user,
                trainer_id=trainer_id,
                **input_serializer.validated_data
            )
        except Http404:
            return not_found(request, "Trainer not found.")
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
                "Trainer reassignment failed.",
                status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response({"data": result})
class TrainerReactivationAPIView(BaseAPIView):
    permission_classes = [IsAuthenticated, IsManager]

    def post(self, request, trainer_id):
        try:
            result = services.trainer_reactivate(
                actor=request.user, trainer_id=trainer_id
            )   
        except Http404:
            return not_found(request, "Trainer not found.")
        except StateConflict as error:
            return state_conflict(request, error)
        return Response({"data": result})
class TrainerHistoryAPIView(BaseAPIView):
    permission_classes = [IsAuthenticated, CanReadTrainerHistory]

    def get(self, request, trainee_id):
        filters_serializer = PaginationSerializer(data=request.query_params)
        if not filters_serializer.is_valid():
            return validation_error(request, filters_serializer.errors)
        try:
            history = selectors.trainer_history(
                actor=request.user, trainee_id=trainee_id
            )
        except Http404:
            return not_found(request, "Trainee not found.")
        return get_paginated_response(
            pagination_class=DefaultPagination,
            serializer_class=TrainerHistorySerializer,
            queryset=history,
            request=request,
            view=self,
        )
