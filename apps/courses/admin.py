from django.contrib import admin

from .models import Category, Course, Lesson, Section


class SectionInline(admin.TabularInline):
    model = Section
    extra = 1


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1
    fields = ("title", "lesson_type", "order", "youtube_url", "privacy", "is_preview", "duration")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "course_count")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "instructor", "category", "price", "discount_price", "status", "is_featured")
    list_filter = ("status", "is_featured", "level", "category")
    search_fields = ("title", "subtitle", "tags")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("instructor", "category")
    inlines = [SectionInline]


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "order", "lesson_count")
    list_filter = ("course",)
    inlines = [LessonInline]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("title", "section", "lesson_type", "privacy", "is_preview", "order")
    list_filter = ("lesson_type", "privacy", "is_preview")
    search_fields = ("title",)
    readonly_fields = ("youtube_id",)
