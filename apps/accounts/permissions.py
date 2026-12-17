from django.contrib.auth import get_user_model
from rest_framework.permissions import BasePermission


class IsTrainee(BasePermission):
    def has_permission(self, request, view):
        User = get_user_model()

        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.TRAINEE
        )

class IsManager(BasePermission):
    def has_permission(self, request, view):
        User = get_user_model()

        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.MANAGER
        )

class IsEmployee(BasePermission):
    def has_permission(self, request, view):
        User = get_user_model()

        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.EMPLOYEE
        )