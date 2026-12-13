from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "entity_type", "entity_id", "action", "created_at")
    list_filter = ("entity_type", "action", "created_at")
    search_fields = ("user__email", "entity_type", "action", "details")
    readonly_fields = ("user", "entity_type", "entity_id", "action", "details", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
