from decimal import Decimal
from rest_framework.exceptions import NotFound
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.fields import empty  
from apps.core.pagination import DefaultPagination
from apps.subscriptions.models import Subscription
from apps.subscriptions.selectors import get_subscriptions

from .exceptions import (
    AccountStateConflictError,
    DomainError,
    DuplicateResourceError,
    InvalidRenewalStateError,
    PaymentAmountMismatchError,
    SubscriptionTypeInactiveError,
    SubscriptionTypeNotFoundError,
    TraineeNotFoundError,
    TrainerInactiveError,
    TrainerNotFoundError,
    UpcomingSubscriptionExistsError,
)
from .models import Trainee
from .permissions import (
    HasAnyRole,
    IsEmployee,
    IsTrainee,
)
from .selectors import (
    get_own_trainee_profile,
    get_trainee_by_id,
    get_trainees,
)
from .services import (
    deactivate_trainee,
    reactivate_trainee,
    register_trainee,
    renew_trainee_subscription,
    reset_trainee_password,
    update_trainee_personal_data,
)


class IsManagerEmployeeOrTrainee(HasAnyRole):
    allowed_roles = ("MANAGER", "EMPLOYEE", "TRAINEE")


class IsManagerEmployeeOrTrainer(HasAnyRole):
    allowed_roles = ("MANAGER", "EMPLOYEE", "TRAINER")


def _error_response(code, message, http_status):
    return Response(
        {
            "error": {
                "code": code,
                "message": message,
                "details": [],
            }
        },
        status=http_status,
    )


def _trainee_not_found_response(message="Trainee not found."):
    return _error_response(
        "TRAINEE_NOT_FOUND",
        message,
        status.HTTP_404_NOT_FOUND,
    )
def _invalid_pagination_response():
    return _error_response(
        "VALIDATION_ERROR",
        "Invalid pagination parameters.",
        status.HTTP_400_BAD_REQUEST,
    )

def _domain_error_response(exc, error_map):
    try:
        code, message, http_status = error_map[type(exc)]
    except KeyError:
        raise exc

    return _error_response(code, message, http_status)


_TRAINEE_NOT_FOUND = (
    "TRAINEE_NOT_FOUND",
    "Trainee not found.",
    status.HTTP_404_NOT_FOUND,
)

_DUPLICATE_RESOURCE = (
    "DUPLICATE_RESOURCE",
    "Email or phone already exists.",
    status.HTTP_409_CONFLICT,
)

_SUBSCRIPTION_TYPE_NOT_FOUND = (
    "NOT_FOUND",
    "Subscription type not found.",
    status.HTTP_404_NOT_FOUND,
)

_SUBSCRIPTION_TYPE_INACTIVE = (
    "STATE_CONFLICT",
    "Subscription type is inactive.",
    status.HTTP_409_CONFLICT,
)

REGISTRATION_ERRORS = {
    TrainerNotFoundError: (
        "NOT_FOUND",
        "Trainer not found.",
        status.HTTP_404_NOT_FOUND,
    ),
    SubscriptionTypeNotFoundError: _SUBSCRIPTION_TYPE_NOT_FOUND,
    TrainerInactiveError: (
        "STATE_CONFLICT",
        "Trainer is inactive.",
        status.HTTP_409_CONFLICT,
    ),
    SubscriptionTypeInactiveError: _SUBSCRIPTION_TYPE_INACTIVE,
    PaymentAmountMismatchError: (
        "VALIDATION_ERROR",
        "Payment amount does not match subscription price.",
        status.HTTP_400_BAD_REQUEST,
    ),
    DuplicateResourceError: _DUPLICATE_RESOURCE,
}

UPDATE_PERSONAL_DATA_ERRORS = {
    TraineeNotFoundError: _TRAINEE_NOT_FOUND,
    DuplicateResourceError: _DUPLICATE_RESOURCE,
}

DEACTIVATION_ERRORS = {
    TraineeNotFoundError: _TRAINEE_NOT_FOUND,
    AccountStateConflictError: (
        "STATE_CONFLICT",
        "Trainee account is already inactive.",
        status.HTTP_409_CONFLICT,
    ),
}

REACTIVATION_ERRORS = {
    TraineeNotFoundError: _TRAINEE_NOT_FOUND,
    AccountStateConflictError: (
        "STATE_CONFLICT",
        "Trainee account is already active.",
        status.HTTP_409_CONFLICT,
    ),
}

PASSWORD_RESET_ERRORS = {
    TraineeNotFoundError: _TRAINEE_NOT_FOUND,
}

SUBSCRIPTION_RENEWAL_ERRORS = {
    TraineeNotFoundError: _TRAINEE_NOT_FOUND,
    SubscriptionTypeNotFoundError: _SUBSCRIPTION_TYPE_NOT_FOUND,
    SubscriptionTypeInactiveError: _SUBSCRIPTION_TYPE_INACTIVE,
    PaymentAmountMismatchError: (
        "VALIDATION_ERROR",
        "Payment amount must be positive "
        "and equal to the subscription price.",
        status.HTTP_400_BAD_REQUEST,
    ),
    AccountStateConflictError: (
        "STATE_CONFLICT",
        "Trainee account is inactive.",
        status.HTTP_409_CONFLICT,
    ),
    UpcomingSubscriptionExistsError: (
        "STATE_CONFLICT",
        "Trainee already has an upcoming subscription.",
        status.HTTP_409_CONFLICT,
    ),
    InvalidRenewalStateError: (
        "STATE_CONFLICT",
        "Invalid subscription state for renewal.",
        status.HTTP_409_CONFLICT,
    ),
}

class IsActiveBooleanField(serializers.BooleanField):    
    default_empty_html = empty

    def to_internal_value(self, data):
        if (
            not isinstance(data, str)
            or data.strip().lower() not in ("true", "false")
        ):
            self.fail("invalid")

        return super().to_internal_value(data.strip().lower())

class TraineeSubscriptionHistoryQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=Subscription.Status.choices,
        required=False,
    )


class TraineeListQuerySerializer(serializers.Serializer):
    is_active = IsActiveBooleanField(required=False) 

    subscription_status = serializers.ChoiceField(
        choices=Subscription.Status.choices,
        required=False,
    )

    trainer_id = serializers.IntegerField(required=False)

    search = serializers.CharField(
        required=False,
        allow_blank=True,
    )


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
        trim_whitespace=False,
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


class TraineeUpdatePersonalDataSerializer(serializers.Serializer):
    full_name = serializers.CharField(
        required=False,
        min_length=1,
        max_length=255,
        allow_blank=False,
    )

    email = serializers.EmailField(
        required=False,
        max_length=255,
    )

    phone = serializers.CharField(
        required=False,
        max_length=20,
        allow_blank=False,
    )

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "At least one field must be provided."
            )

        return attrs


class TraineePasswordResetSerializer(serializers.Serializer):
    new_password = serializers.CharField(
        required=True,
        write_only=True,
        trim_whitespace=False,
    )

    confirm_new_password = serializers.CharField(
        required=True,
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_new_password"]:
            raise serializers.ValidationError({
                "confirm_new_password": "Passwords do not match."
            })

        return attrs


class TraineeSubscriptionRenewalSerializer(serializers.Serializer):
    subscription_type_id = serializers.IntegerField(
        required=True,
    )

    payment_amount = serializers.DecimalField(
        required=True,
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )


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


class TraineeRenewedSubscriptionResponseSerializer(
    serializers.Serializer
):
    id = serializers.IntegerField()
    trainee_id = serializers.IntegerField()
    type_name = serializers.CharField()
    duration_months = serializers.IntegerField()
    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
    )
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    status = serializers.CharField()


class TraineeSubscriptionRenewalResponseSerializer(
    serializers.Serializer
):
    subscription = TraineeRenewedSubscriptionResponseSerializer()
    payment = PaymentResponseSerializer()


class CurrentTrainerResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField(source="trainer.id")
    full_name = serializers.CharField(source="trainer.user.full_name")


class CurrentTrainerDetailResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField(source="trainer.id")
    full_name = serializers.CharField(source="trainer.user.full_name")
    email = serializers.EmailField(source="trainer.user.email")


class CurrentTrainerOwnProfileResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField(source="trainer.id")
    full_name = serializers.CharField(source="trainer.user.full_name")
    email = serializers.EmailField(source="trainer.user.email")
    phone = serializers.CharField(source="trainer.user.phone")


class CurrentSubscriptionResponseSerializer(serializers.Serializer):
    status = serializers.CharField()
    end_date = serializers.DateField()


class TraineeSubscriptionHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = (
            "id",
            "type_name",
            "duration_months",
            "price",
            "start_date",
            "end_date",
            "status",
        )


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


class TraineeOwnProfileResponseSerializer(serializers.ModelSerializer):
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

        return CurrentTrainerOwnProfileResponseSerializer(
            assignments[0]
        ).data

    def get_current_subscription(self, obj):
        subscriptions = obj.active_subscriptions

        if not subscriptions:
            return None

        return CurrentSubscriptionResponseSerializer(
            subscriptions[0]
        ).data


class TraineeUpdatePersonalDataResponseSerializer(
    serializers.ModelSerializer
):
    full_name = serializers.CharField(source="user.full_name")
    email = serializers.EmailField(source="user.email")
    phone = serializers.CharField(source="user.phone")
    account_is_active = serializers.BooleanField(
        source="user.is_active"
    )

    class Meta:
        model = Trainee
        fields = (
            "id",
            "full_name",
            "email",
            "phone",
            "account_is_active",
        )




class TraineeRegistrationAPIView(APIView):

    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [IsEmployee]

        elif self.request.method == "GET":
            permission_classes = [IsManagerEmployeeOrTrainer]

        else:
            permission_classes = self.permission_classes

        return [
            permission()
            for permission in permission_classes
        ]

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

        try:
            page = paginator.paginate_queryset(
                trainees,
                request,
                view=self,
            )
        except NotFound:
            return _invalid_pagination_response()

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

        except DomainError as exc:
            return _domain_error_response(exc, REGISTRATION_ERRORS)

        response_serializer = TraineeRegistrationResponseSerializer(
            result
        )

        return Response(
            {"data": response_serializer.data},
            status=status.HTTP_201_CREATED,
        )

class TraineeDetailAPIView(APIView):
    permission_classes = [IsManagerEmployeeOrTrainer]

    def get_permissions(self):
        if self.request.method == "GET":
            permission_classes = [IsManagerEmployeeOrTrainer]

        elif self.request.method == "PATCH":
            permission_classes = [IsEmployee]

        else:
            permission_classes = self.permission_classes

        return [
            permission()
            for permission in permission_classes
        ]

    def get(self, request, trainee_id):
        trainee = get_trainee_by_id(
            trainee_id=trainee_id,
            user=request.user,
        )

        if trainee is None:
            return _trainee_not_found_response()

        serializer = TraineeDetailResponseSerializer(trainee)

        return Response(
            {"data": serializer.data},
            status=status.HTTP_200_OK,
        )

    def patch(self, request, trainee_id):
        serializer = TraineeUpdatePersonalDataSerializer(
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)

        try:
            trainee = update_trainee_personal_data(
                trainee_id=trainee_id,
                **serializer.validated_data,
            )

        except DomainError as exc:
            return _domain_error_response(
                exc,
                UPDATE_PERSONAL_DATA_ERRORS,
            )

        response_serializer = (
            TraineeUpdatePersonalDataResponseSerializer(trainee)
        )

        return Response(
            {"data": response_serializer.data},
            status=status.HTTP_200_OK,
        )

class TraineeDeactivateAPIView(APIView):
    permission_classes = [IsEmployee]

    def post(self, request, trainee_id):
        try:
            result = deactivate_trainee(
                trainee_id=trainee_id,
                performed_by=request.user,
            )

        except DomainError as exc:
            return _domain_error_response(exc, DEACTIVATION_ERRORS)

        trainee = result["trainee"]
        audit_log = result["audit_log"]

        return Response(
            {
                "data": {
                    "trainee_id": trainee.id,
                    "account_is_active": trainee.user.is_active,
                    "deactivated_at": audit_log.created_at,
                    "deactivated_by": audit_log.user_id,
                }
            },
            status=status.HTTP_200_OK,
        )


class TraineeReactivateAPIView(APIView):
    permission_classes = [IsEmployee]

    def post(self, request, trainee_id):
        try:
            result = reactivate_trainee(
                trainee_id=trainee_id,
                performed_by=request.user,
            )

        except DomainError as exc:
            return _domain_error_response(exc, REACTIVATION_ERRORS)

        trainee = result["trainee"]
        audit_log = result["audit_log"]

        return Response(
            {
                "data": {
                    "trainee_id": trainee.id,
                    "account_is_active": trainee.user.is_active,
                    "reactivated_at": audit_log.created_at,
                    "reactivated_by": audit_log.user_id,
                }
            },
            status=status.HTTP_200_OK,
        )


class TraineePasswordResetAPIView(APIView):
    permission_classes = [IsEmployee]

    def post(self, request, trainee_id):
        serializer = TraineePasswordResetSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            trainee = reset_trainee_password(
                trainee_id=trainee_id,
                new_password=serializer.validated_data["new_password"],
            )

        except DomainError as exc:
            return _domain_error_response(exc, PASSWORD_RESET_ERRORS)

        return Response(
            {
                "data": {
                    "trainee_id": trainee.id,
                    "message": "Trainee password has been reset.",
                }
            },
            status=status.HTTP_200_OK,
        )


class TraineeOwnProfileAPIView(APIView):
    permission_classes = [IsTrainee]

    def get(self, request):
        trainee = get_own_trainee_profile(
            user=request.user
        )

        if trainee is None:
            return _trainee_not_found_response(
                "Trainee profile not found."
            )

        serializer = TraineeOwnProfileResponseSerializer(trainee)

        return Response(
            {"data": serializer.data},
            status=status.HTTP_200_OK,
        )

class TraineeSubscriptionHistoryAPIView(APIView):

    def get_permissions(self):
        if self.request.method == "GET":
            permission_classes = [IsManagerEmployeeOrTrainee]

        elif self.request.method == "POST":
            permission_classes = [IsEmployee]

        else:
            permission_classes = self.permission_classes

        return [
            permission()
            for permission in permission_classes
        ]

    def get(self, request, trainee_id):
        query_serializer = TraineeSubscriptionHistoryQuerySerializer(
            data=request.query_params
        )
        query_serializer.is_valid(raise_exception=True)


        trainee = get_trainee_by_id(
            trainee_id=trainee_id,
            user=request.user,
        )

        if trainee is None:
            return _trainee_not_found_response()

        subscriptions = get_subscriptions(
            status=query_serializer.validated_data.get("status"),
            trainee_id=trainee.id,
        )

        paginator = DefaultPagination()

        try:
            page = paginator.paginate_queryset(
                subscriptions,
                request,
                view=self,
            )
        except NotFound:
            return _invalid_pagination_response()

        serializer = TraineeSubscriptionHistorySerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(serializer.data)

    def post(self, request, trainee_id):
        serializer = TraineeSubscriptionRenewalSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            result = renew_trainee_subscription(
                trainee_id=trainee_id,
                **serializer.validated_data,
            )

        except DomainError as exc:
            return _domain_error_response(
                exc,
                SUBSCRIPTION_RENEWAL_ERRORS,
            )

        response_serializer = TraineeSubscriptionRenewalResponseSerializer(
            result
        )

        return Response(
            {"data": response_serializer.data},
            status=status.HTTP_201_CREATED,
        )