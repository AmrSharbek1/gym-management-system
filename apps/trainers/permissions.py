from rest_framework.permissions import BasePermission


class HasRequiredRole(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        method = "GET" if request.method == "HEAD" else request.method
        return bool(
            user.is_authenticated
            and user.is_active
            and user.role in view.allowed_roles.get(method, ())
        )
