from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import EmailVerification, Profile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "role", "is_email_verified", "is_staff", "date_joined")
    list_filter = ("role", "is_email_verified", "is_staff", "is_active")
    search_fields = ("username", "email", "first_name", "last_name")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("LMS", {"fields": ("role", "is_email_verified", "phone", "avatar")}),
    )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "headline", "country")
    search_fields = ("user__username", "user__email", "headline")


admin.site.register(EmailVerification)
