from django.contrib.auth import get_user_model
from rest_framework.permissions import BasePermission

class HasAnyRole(BasePermission):
    """Allow access only to authenticated users whose role is in allowed_roles."""

    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and getattr(user, "role", None) in self.allowed_roles
        )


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