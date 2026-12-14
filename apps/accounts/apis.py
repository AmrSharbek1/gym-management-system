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
)
from apps.accounts.permissions import IsTrainee

from django.core.exceptions import ValidationError as DjangoValidationError
class UserLoginInputSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class UserPasswordChangeInputSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_new_password']:
            raise serializers.ValidationError(
            "New password and confirmation do not match."
        )

        return attrs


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