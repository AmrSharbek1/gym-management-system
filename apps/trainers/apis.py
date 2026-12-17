from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsManager
from apps.core.apis import BaseAPIView
from apps.core.pagination import DefaultPagination
from apps.trainers.exceptions import duplicate_resource, not_found, validation_error

from . import selectors, services
from .pagination import get_paginated_response
from .permissions import IsManagerOrEmployee, IsTrainer
from .serializers import (
    TrainerCreatedSerializer,
    TrainerDetailSerializer,
    TrainerFilterSerializer,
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
