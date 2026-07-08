from django.contrib import admin

from .models import Enrollment, LessonProgress, Review, Wishlist


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "status", "purchase_date", "progress_percent")
    list_filter = ("status",)
    search_fields = ("student__email", "course__title")
    autocomplete_fields = ("student", "course")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "rating", "is_approved", "created_at")
    list_filter = ("is_approved", "rating")
    actions = ["approve_reviews"]

    @admin.action(description="Approve selected reviews")
    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)


admin.site.register(LessonProgress)
admin.site.register(Wishlist)
