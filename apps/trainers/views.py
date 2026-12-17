from rest_framework import status
from rest_framework.response import Response

from apps.accounts.models import User
from . import selectors, services
from .apis import DomainAPIView
from .serializers import (
    TrainerCreatedSerializer,
    TrainerDetailSerializer,
    TrainerFilterSerializer,
    TrainerInputSerializer,
    TrainerOutputSerializer,
    TrainerSummarySerializer,
    TrainerUpdateSerializer,
)

STAFF = (User.Role.MANAGER, User.Role.EMPLOYEE)


class TrainerListCreateAPIView(DomainAPIView):
    allowed_roles = {"GET": STAFF, "POST": (User.Role.MANAGER,)}

    def get(self, request):
        filters_serializer = TrainerFilterSerializer(data=request.query_params.dict())
        filters_serializer.is_valid(raise_exception=True)
        filters = filters_serializer.validated_data
        trainers = selectors.trainer_list(
            search=filters.get("search"), is_active=filters.get("is_active")
        )
        return self.paginate(trainers, TrainerDetailSerializer)

    def post(self, request):
        input_serializer = TrainerInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        trainer = services.trainer_create(
            actor=request.user, **input_serializer.validated_data
        )
        return Response(
            {"data": TrainerCreatedSerializer(trainer).data},
            status=status.HTTP_201_CREATED,
        )


class TrainerDetailAPIView(DomainAPIView):
    allowed_roles = {"GET": STAFF, "PATCH": (User.Role.MANAGER,)}

    def get(self, request, trainer_id):
        trainer = selectors.trainer_get(trainer_id=trainer_id)
        return Response({"data": TrainerDetailSerializer(trainer).data})

    def patch(self, request, trainer_id):
        input_serializer = TrainerUpdateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        trainer = services.trainer_update(
            actor=request.user, trainer_id=trainer_id, **input_serializer.validated_data
        )
        return Response({"data": TrainerOutputSerializer(trainer).data})


class TrainerSummaryAPIView(DomainAPIView):
    allowed_roles = {"GET": (User.Role.TRAINER,)}

    def get(self, request):
        trainer = selectors.trainer_summary(user=request.user)
        return Response({"data": TrainerSummarySerializer(trainer).data})
