from rest_framework.permissions import BasePermission

from apps.accounts.models import User
class IsTrainer(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role == User.Role.TRAINER
        )
class IsTrainerOrTrainee(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in (User.Role.TRAINER, User.Role.TRAINEE)
        )
