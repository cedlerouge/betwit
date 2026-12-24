from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "email_verified", "is_active", "is_staff")
    fieldsets = BaseUserAdmin.fieldsets + (("Betwit", {"fields": ("email_verified", "timezone")}),)
    add_fieldsets = (
        (None, {"fields": ("username", "email", "usable_password", "password1", "password2")}),
    )

    def get_readonly_fields(self, request, obj=None):
        """Seul un superutilisateur distribue les droits : sinon on pourrait se les donner."""
        fields = super().get_readonly_fields(request, obj)
        if request.user.is_superuser:
            return fields
        return (*fields, "is_staff", "is_superuser", "groups", "user_permissions")

    def _allowed_on(self, request, obj):
        # Changer le mot de passe d'un organisateur reviendrait à prendre ses droits.
        return obj is None or request.user.is_superuser or not (obj.is_staff or obj.is_superuser)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and self._allowed_on(request, obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and self._allowed_on(request, obj)
