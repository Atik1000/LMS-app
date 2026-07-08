"""Reusable class-based-view mixins for role enforcement."""
from django.contrib import messages
from django.contrib.auth.mixins import AccessMixin
from django.shortcuts import redirect


class RoleRequiredMixin(AccessMixin):
    """Restrict a view to users whose ``role`` is in ``allowed_roles``.

    Superusers always pass. Unauthenticated users are sent to login.
    """

    allowed_roles: tuple[str, ...] = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if request.user.is_superuser or request.user.role in self.allowed_roles:
            return super().dispatch(request, *args, **kwargs)
        messages.error(request, "You do not have permission to access that area.")
        return redirect("core:home")


class AdminRequiredMixin(RoleRequiredMixin):
    allowed_roles = ("admin",)


class InstructorRequiredMixin(RoleRequiredMixin):
    allowed_roles = ("admin", "instructor")


class StudentRequiredMixin(RoleRequiredMixin):
    allowed_roles = ("student",)


class StaffAreaMixin(RoleRequiredMixin):
    """Admin dashboard access — admins and instructors."""

    allowed_roles = ("admin", "instructor")
