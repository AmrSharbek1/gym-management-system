from django.contrib.auth import get_user_model
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from apps.core.apis import BaseAPIView
from apps.accounts.services import (
    is_login_blocked,
    record_failed_login,
    reset_login_attempts,
    user_password_change,
    employee_create,
    employee_update,
    employee_set_active,
)
from apps.accounts.permissions import IsTrainee, IsManager

from django.core.exceptions import ValidationError as DjangoValidationError

from apps.accounts.selectors import employee_list, employee_get
from apps.core.pagination import DefaultPagination


from django.db import IntegrityError


class UserLoginInputSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class UserPasswordChangeInputSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_new_password"]:
            raise serializers.ValidationError(
                "New password and confirmation do not match."
            )

        return attrs


class EmployeeOutputSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = [
            "id",
            "email",
            "full_name",
            "phone",
            "role",
            "is_active",
            "created_at",
            "updated_at",
        ]


class EmployeeCreateInputSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=20)
    initial_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )


class EmployeeUpdateInputSerializer(serializers.Serializer):
    full_name = serializers.CharField(
        max_length=255,
        required=False,
    )
    email = serializers.EmailField(
        required=False,
    )
    phone = serializers.CharField(
        max_length=20,
        required=False,
    )

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("At least one field is required.")

        return attrs


class EmployeeListAPIView(BaseAPIView):
    permission_classes = [IsManager]
    pagination_class = DefaultPagination

    def get(self, request):
        is_active = request.query_params.get("is_active")
        search = request.query_params.get("search")

        if is_active is not None:
            if is_active.lower() == "true":
                is_active = True
            elif is_active.lower() == "false":
                is_active = False
            else:
                return Response(
                    {
                        "error": {
                            "code": "VALIDATION_ERROR",
                            "message": "Invalid is_active value. Use true or false.",
                            "details": [],
                        },
                        "meta": {
                            "request_id": request.request_id,
                        },
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
        queryset = employee_list(is_active=is_active, search=search)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = EmployeeOutputSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class EmployeeDetailAPIView(BaseAPIView):
    permission_classes = [IsManager]

    def get(self, request, employee_id):
        employee = employee_get(employee_id=employee_id)
        if employee is None:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Employee not found.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = EmployeeOutputSerializer(employee)

        return Response(
            {
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class EmployeeUpdateAPIView(BaseAPIView):
    permission_classes = [IsManager]

    def patch(self, request, employee_id):
        serializer = EmployeeUpdateInputSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid employee data.",
                        "details": serializer.errors,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        employee = employee_get(employee_id=employee_id)

        if employee is None:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Employee not found.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            employee = employee_update(
                user=employee,
                **serializer.validated_data,
            )

        except DjangoValidationError as e:
            duplicate_fields = {"email", "phone"}

            if duplicate_fields.intersection(e.message_dict):
                return Response(
                    {
                        "error": {
                            "code": "DUPLICATE_RESOURCE",
                            "message": "Email or phone number is already in use.",
                            "details": e.message_dict,
                        },
                        "meta": {
                            "request_id": request.request_id,
                        },
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid employee data.",
                        "details": e.message_dict,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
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
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "data": {
                    "id": employee.id,
                    "email": employee.email,
                    "full_name": employee.full_name,
                    "phone": employee.phone,
                    "role": employee.role,
                    "is_active": employee.is_active,
                    "updated_at": employee.updated_at,
                }
            },
            status=status.HTTP_200_OK,
        )


class EmployeeDeactivateAPIView(BaseAPIView):
    permission_classes = [IsManager]

    def post(self, request, employee_id):
        employee = employee_get(employee_id=employee_id)

        if employee is None:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Employee not found.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            audit_log = employee_set_active(
                user=employee,
                is_active=False,
                performed_by=request.user,
            )

        except DjangoValidationError as e:
            if not hasattr(e, "message_dict") or "is_active" not in e.message_dict:
                raise

            return Response(
                {
                    "error": {
                    "code": "STATE_CONFLICT",
                    "message": "Employee is already inactive.",
                    "details": [],
                    },
                    "meta": {
                    "request_id": request.request_id,
                    },
                },
                 status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "data": {
                    "employee_id": employee.id,
                    "is_active": employee.is_active,
                    "deactivated_at": audit_log.created_at,
                    "deactivated_by": audit_log.user_id,
                }
            },
            status=status.HTTP_200_OK,
        )

class EmployeeReactivateAPIView(BaseAPIView):
    permission_classes = [IsManager]

    def post(self, request, employee_id):
        employee = employee_get(employee_id=employee_id)

        if employee is None:
            return Response(
                {
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Employee not found.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            audit_log = employee_set_active(
                user=employee,
                is_active=True,
                performed_by=request.user,
            )

        except DjangoValidationError as e:
            if not hasattr(e, "message_dict") or "is_active" not in e.message_dict:
                raise

            return Response(
                {
                    "error": {
                        "code": "STATE_CONFLICT",
                        "message": "Employee is already active.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "data": {
                    "employee_id": employee.id,
                    "is_active": employee.is_active,
                    "reactivated_at": audit_log.created_at,
                    "reactivated_by": audit_log.user_id,
                }
            },
            status=status.HTTP_200_OK,
        )


class EmployeeCreateAPIView(BaseAPIView):
    permission_classes = [IsManager]

    def post(self, request):
        serializer = EmployeeCreateInputSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid employee data.",
                        "details": serializer.errors,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            employee = employee_create(
                email=serializer.validated_data["email"],
                full_name=serializer.validated_data["full_name"],
                phone=serializer.validated_data["phone"],
                initial_password=serializer.validated_data["initial_password"],
            )

        except DjangoValidationError as e:
            duplicate_fields = {"email", "phone"}

            if duplicate_fields.intersection(e.message_dict):
                return Response(
                    {
                        "error": {
                            "code": "DUPLICATE_RESOURCE",
                            "message": "Email or phone number is already in use.",
                            "details": e.message_dict,
                        },
                        "meta": {
                            "request_id": request.request_id,
                        },
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid employee data.",
                        "details": e.message_dict,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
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
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "data": {
                    "id": employee.id,
                    "email": employee.email,
                    "full_name": employee.full_name,
                    "phone": employee.phone,
                    "role": employee.role,
                    "is_active": employee.is_active,
                    "created_at": employee.created_at,
                }
            },
            status=status.HTTP_201_CREATED,
        )


class UserLoginAPIView(BaseAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserLoginInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]
        if is_login_blocked(email):
            return Response(
                {
                    "error": {
                        "code": "RATE_LIMITED",
                        "message": "Too many failed login attempts. Try again later.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        User = get_user_model()
        user = User.objects.filter(email=email).first()

        if user is None or not user.check_password(password):
            record_failed_login(email)
            return Response(
                {
                    "error": {
                        "code": "INVALID_CREDENTIALS",
                        "message": "Email or password is incorrect.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )
        reset_login_attempts(email)
        if not user.is_active:
            return Response(
                {
                    "error": {
                        "code": "ACCOUNT_INACTIVE",
                        "message": "This account is suspended. Contact the club administration.",
                        "details": [],
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        refresh = RefreshToken.for_user(user)
        access = refresh.access_token
        return Response(
            {
                "data": {
                    "access_token": str(access),
                    "token_type": "Bearer",
                    "user": {
                        "id": user.id,
                        "email": user.email,
                        "full_name": user.full_name,
                        "role": user.role,
                        "is_active": user.is_active,
                    },
                }
            },
            status=status.HTTP_200_OK,
        )


class UserPasswordChangeAPIView(BaseAPIView):
    permission_classes = [IsTrainee]

    def post(self, request):
        serializer = UserPasswordChangeInputSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Invalid password data.",
                        "details": serializer.errors,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        current_password = serializer.validated_data["current_password"]
        new_password = serializer.validated_data["new_password"]

        try:
            user_password_change(
                user=request.user,
                current_password=current_password,
                new_password=new_password,
            )

        except DjangoValidationError as e:
            if "current_password" in e.message_dict:
                return Response(
                    {
                        "error": {
                            "code": "INVALID_CURRENT_PASSWORD",
                            "message": "The current password is incorrect.",
                            "details": [],
                        },
                        "meta": {
                            "request_id": request.request_id,
                        },
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "The new password does not meet the password policy.",
                        "details": e.messages,
                    },
                    "meta": {
                        "request_id": request.request_id,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "data": {
                    "message": "Password changed successfully.",
                }
            },
            status=status.HTTP_200_OK,
        )
