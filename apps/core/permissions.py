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
