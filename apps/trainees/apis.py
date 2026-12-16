
from decimal import Decimal

from rest_framework import serializers, status
from rest_framework.fields import empty
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.exceptions import (
    TrainerNotFoundError,
    SubscriptionTypeNotFoundError,
    TrainerInactiveError,
    SubscriptionTypeInactiveError,
    PaymentAmountMismatchError,
    DuplicateResourceError,
)
from apps.core.pagination import DefaultPagination
from apps.trainees.permissions import HasAnyRole, IsEmployee

from .models import Trainee
from .selectors import get_trainees, get_trainee_by_id
from .services import register_trainee


# Permissions

class IsManagerEmployeeOrTrainer(HasAnyRole):
    allowed_roles = ("MANAGER", "EMPLOYEE", "TRAINER")


# Request Serializers

class TraineeRegistrationSerializer(serializers.Serializer):
    full_name = serializers.CharField(
        required=True,
        min_length=1,
        max_length=255,
    )
    email = serializers.EmailField(
        required=True,
        max_length=255,
    )
    phone = serializers.CharField(
        required=True,
        max_length=20,
    )
    initial_password = serializers.CharField(
        required=True,
        write_only=True,
    )
    trainer_id = serializers.IntegerField(
        required=True,
    )
    subscription_type_id = serializers.IntegerField(
        required=True,
    )
    payment_amount = serializers.DecimalField(
        required=True,
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )


class IsActiveBooleanField(serializers.BooleanField):
    default_empty_html = empty

    def to_internal_value(self, data):
        if (
            not isinstance(data, str)
            or data.strip().lower() not in ("true", "false")
        ):
            self.fail("invalid")

        return super().to_internal_value(data.strip().lower())


class TraineeListQuerySerializer(serializers.Serializer):
    is_active = IsActiveBooleanField(required=False)

    subscription_status = serializers.ChoiceField(
        choices=["UPCOMING", "ACTIVE", "EXPIRED"],
        required=False,
    )

    trainer_id = serializers.IntegerField(required=False)

    search = serializers.CharField(
        required=False,
        allow_blank=True,
    )


# Response Serializers

class RegisteredTraineeResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    user_id = serializers.IntegerField()
    full_name = serializers.CharField(source="user.full_name")
    email = serializers.EmailField(source="user.email")
    phone = serializers.CharField(source="user.phone")
    is_active = serializers.BooleanField(source="user.is_active")


class TrainerAssignmentResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    trainer_id = serializers.IntegerField()
    assigned_at = serializers.DateTimeField()


class SubscriptionResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    subscription_type_id = serializers.IntegerField()
    type_name = serializers.CharField()
    duration_months = serializers.IntegerField()
    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
    )
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    status = serializers.CharField()


class PaymentResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
    )
    payment_date = serializers.DateTimeField()


class TraineeRegistrationResponseSerializer(serializers.Serializer):
    trainee = RegisteredTraineeResponseSerializer()
    trainer_assignment = TrainerAssignmentResponseSerializer()
    subscription = SubscriptionResponseSerializer()
    payment = PaymentResponseSerializer()


class CurrentTrainerResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField(source="trainer.id")
    full_name = serializers.CharField(source="trainer.user.full_name")


class CurrentTrainerDetailResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField(source="trainer.id")
    full_name = serializers.CharField(source="trainer.user.full_name")
    email = serializers.EmailField(source="trainer.user.email")


class CurrentSubscriptionResponseSerializer(serializers.Serializer):
    status = serializers.CharField()
    end_date = serializers.DateField()


class TraineeListResponseSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="user.full_name")
    email = serializers.EmailField(source="user.email")
    phone = serializers.CharField(source="user.phone")
    account_is_active = serializers.BooleanField(source="user.is_active")

    current_trainer = serializers.SerializerMethodField()
    current_subscription = serializers.SerializerMethodField()

    class Meta:
        model = Trainee
        fields = (
            "id",
            "full_name",
            "email",
            "phone",
            "account_is_active",
            "current_trainer",
            "current_subscription",
        )

    def get_current_trainer(self, obj):
        assignments = obj.current_assignments

        if not assignments:
            return None

        return CurrentTrainerResponseSerializer(assignments[0]).data

    def get_current_subscription(self, obj):
        subscriptions = obj.active_subscriptions

        if not subscriptions:
            return None

        return CurrentSubscriptionResponseSerializer(
            subscriptions[0]
        ).data


class TraineeDetailResponseSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id")
    full_name = serializers.CharField(source="user.full_name")
    email = serializers.EmailField(source="user.email")
    phone = serializers.CharField(source="user.phone")
    account_is_active = serializers.BooleanField(source="user.is_active")

    current_trainer = serializers.SerializerMethodField()
    current_subscription = serializers.SerializerMethodField()

    class Meta:
        model = Trainee
        fields = (
            "id",
            "user_id",
            "full_name",
            "email",
            "phone",
            "account_is_active",
            "current_trainer",
            "current_subscription",
        )

    def get_current_trainer(self, obj):
        assignments = obj.current_assignments

        if not assignments:
            return None

        return CurrentTrainerDetailResponseSerializer(
            assignments[0]
        ).data

    def get_current_subscription(self, obj):
        subscriptions = obj.active_subscriptions

        if not subscriptions:
            return None

        return CurrentSubscriptionResponseSerializer(
            subscriptions[0]
        ).data


# APIViews

class TraineeRegistrationAPIView(APIView):

    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [IsEmployee]

        elif self.request.method == "GET":
            permission_classes = [IsManagerEmployeeOrTrainer]

        else:
            permission_classes = self.permission_classes

        return [permission() for permission in permission_classes]

    def get(self, request):
        query_serializer = TraineeListQuerySerializer(
            data=request.query_params
        )
        query_serializer.is_valid(raise_exception=True)

        filters = query_serializer.validated_data

        if (
            request.user.role == "TRAINER"
            and "trainer_id" in filters
        ):
            raise serializers.ValidationError({
                "trainer_id": "This filter is not available for trainers."
            })

        trainees = get_trainees(
            user=request.user,
            **filters,
        )

        paginator = DefaultPagination()
        page = paginator.paginate_queryset(
            trainees,
            request,
            view=self,
        )

        response_serializer = TraineeListResponseSerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(
            response_serializer.data
        )

    def post(self, request):
        serializer = TraineeRegistrationSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            result = register_trainee(
                **serializer.validated_data
            )

        except TrainerNotFoundError:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Trainer not found.",
                        "details": [],
                    }
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except SubscriptionTypeNotFoundError:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Subscription type not found.",
                        "details": [],
                    }
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except TrainerInactiveError:
            return Response(
                {
                    "error": {
                        "code": "STATE_CONFLICT",
                        "message": "Trainer is inactive.",
                        "details": [],
                    }
                },
                status=status.HTTP_409_CONFLICT,
            )

        except SubscriptionTypeInactiveError:
            return Response(
                {
                    "error": {
                        "code": "STATE_CONFLICT",
                        "message": "Subscription type is inactive.",
                        "details": [],
                    }
                },
                status=status.HTTP_409_CONFLICT,
            )

        except PaymentAmountMismatchError:
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": (
                            "Payment amount does not match "
                            "subscription price."
                        ),
                        "details": [],
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        except DuplicateResourceError:
            return Response(
                {
                    "error": {
                        "code": "DUPLICATE_RESOURCE",
                        "message": "Email or phone already exists.",
                        "details": [],
                    }
                },
                status=status.HTTP_409_CONFLICT,
            )

        response_serializer = TraineeRegistrationResponseSerializer({
            "trainee": result["trainee"],
            "trainer_assignment": result["trainer_assignment"],
            "subscription": result["subscription"],
            "payment": result["payment"],
        })

        return Response(
            {"data": response_serializer.data},
            status=status.HTTP_201_CREATED,
        )


class TraineeDetailAPIView(APIView):
    permission_classes = [IsManagerEmployeeOrTrainer]

    def get(self, request, trainee_id):
        trainee = get_trainee_by_id(
            trainee_id=trainee_id,
            user=request.user,
        )

        if trainee is None:
            return Response(
                {
                    "error": {
                        "code": "TRAINEE_NOT_FOUND",
                        "message": "Trainee not found.",
                        "details": [],
                    }
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TraineeDetailResponseSerializer(trainee)

        return Response(
            {"data": serializer.data},
            status=status.HTTP_200_OK,
        )
