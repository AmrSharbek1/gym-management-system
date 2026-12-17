from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.accounts.permissions import IsManager
from apps.core.apis import BaseAPIView
from apps.core.pagination import DefaultPagination
from . import selectors, services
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
    pagination_class = DefaultPagination

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsManager()]
        return [IsAuthenticated(), IsManagerOrEmployee()]

    def get(self, request):
        filters_serializer = TrainerFilterSerializer(data=request.query_params)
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
        filters = filters_serializer.validated_data
        trainers = selectors.trainer_list(
            search=filters.get("search"), is_active=filters.get("is_active")
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(trainers, request, view=self)
        serializer = TrainerDetailSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
    def post(self, request):
        input_serializer = TrainerInputSerializer(data=request.data)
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
            trainer = services.trainer_create(
                actor=request.user, **input_serializer.validated_data
            )
        except DjangoValidationError as error:
            details = error.message_dict
            if "initial_password" not in details and {"email", "phone"}.intersection(
                details
            ):
                return Response(
                    {
                        "error": {
                            "code": "DUPLICATE_RESOURCE",
                            "message": "Email or phone number is already in use.",
                            "details": details,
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
                        "details": details,
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        except IntegrityError:
            return Response(
                {
                    "error": {
                        "code": "DUPLICATE_RESOURCE",
                        "message": "Email or phone number is already in use.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_409_CONFLICT,
            )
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
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainer not found.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response({"data": TrainerDetailSerializer(trainer).data})
    def patch(self, request, trainer_id):
        input_serializer = TrainerUpdateSerializer(data=request.data)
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
            trainer = services.trainer_update(
                actor=request.user,
                trainer_id=trainer_id,
                **input_serializer.validated_data
            )
        except Http404:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainer not found.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        except DjangoValidationError as error:
            details = error.message_dict
            if "initial_password" not in details and {"email", "phone"}.intersection(
                details
            ):
                return Response(
                    {
                        "error": {
                            "code": "DUPLICATE_RESOURCE",
                            "message": "Email or phone number is already in use.",
                            "details": details,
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
                        "details": details,
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        except IntegrityError:
            return Response(
                {
                    "error": {
                        "code": "DUPLICATE_RESOURCE",
                        "message": "Email or phone number is already in use.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response({"data": TrainerOutputSerializer(trainer).data})

class TrainerSummaryAPIView(BaseAPIView):
    permission_classes = [IsAuthenticated, IsTrainer]

    def get(self, request):
        trainer = selectors.trainer_summary(user=request.user)
        if trainer is None:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainer not found.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response({"data": TrainerSummarySerializer(trainer).data})


class TrainerDeactivationAPIView(BaseAPIView):
    permission_classes = [IsAuthenticated, IsManager]

    def post(self, request, trainer_id):
        try:
            result = services.trainer_deactivation_request(
                actor=request.user, trainer_id=trainer_id
            )
        except Http404:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainer not found.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        except DjangoValidationError as error:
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
        return Response({"data": result}, status=status.HTTP_202_ACCEPTED)


class AssignedTraineeListAPIView(BaseAPIView):
    pagination_class = DefaultPagination
    permission_classes = [IsAuthenticated, CanListAssignedTrainees]

    def get(self, request, trainer_id):
        filters_serializer = AssignedTraineeFilterSerializer(data=request.query_params)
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
        filters = filters_serializer.validated_data
        try:
            trainees = selectors.assigned_trainee_list(
                trainer_id=trainer_id,
                actor=request.user,
                search=filters.get("search"),
                account_is_active=filters.get("account_is_active"),
            )
        except Http404:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainer not found.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(trainees, request, view=self)
        serializer = AssignedTraineeSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class TrainerReassignmentAPIView(BaseAPIView):
    permission_classes = [IsAuthenticated, IsEmployee]

    def post(self, request, trainer_id):
        input_serializer = ReassignmentInputSerializer(data=request.data)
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
            result = services.trainer_reassign(
                actor=request.user,
                trainer_id=trainer_id,
                **input_serializer.validated_data
            )
        except Http404:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainer not found.",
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
                        "message": "Trainer reassignment failed.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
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
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainer not found.",
                        "details": [],
                    },
                    "meta": {"request_id": request.request_id},
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        except DjangoValidationError as error:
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
        return Response({"data": result})
class TrainerHistoryAPIView(BaseAPIView):
    pagination_class = DefaultPagination
    permission_classes = [IsAuthenticated, CanReadTrainerHistory]

    def get(self, request, trainee_id):
        filters_serializer = PaginationSerializer(data=request.query_params)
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
            history = selectors.trainer_history(
                actor=request.user, trainee_id=trainee_id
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
        page = paginator.paginate_queryset(history, request, view=self)
        serializer = TrainerHistorySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
