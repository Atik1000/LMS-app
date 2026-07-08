from django.contrib import admin

from .models import LiveClass


@admin.register(LiveClass)
class LiveClassAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "instructor", "provider", "scheduled_at", "status")
    list_filter = ("provider", "status")
    search_fields = ("title", "course__title")
    autocomplete_fields = ("course", "instructor")
