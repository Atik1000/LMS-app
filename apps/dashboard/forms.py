"""Dashboard CRUD forms."""
from django import forms

from apps.core.models import SiteSetting
from apps.courses.models import Category, Course, Lesson, Section
from apps.orders.models import Coupon


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = [
            "title", "subtitle", "description", "thumbnail", "cover_image",
            "category", "price", "discount_price", "level", "language", "duration",
            "requirements", "outcomes", "tags", "status", "is_featured",
            "seo_title", "seo_description",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "requirements": forms.Textarea(attrs={"rows": 4, "placeholder": "One per line"}),
            "outcomes": forms.Textarea(attrs={"rows": 4, "placeholder": "One per line"}),
            "seo_description": forms.Textarea(attrs={"rows": 2}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "icon", "description", "image", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class SectionForm(forms.ModelForm):
    class Meta:
        model = Section
        fields = ["title", "order"]


class LessonForm(forms.ModelForm):
    class Meta:
        model = Lesson
        fields = [
            "section", "title", "lesson_type", "description", "order",
            "duration", "youtube_url", "attachment", "is_preview", "privacy",
        ]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, course=None, **kwargs):
        super().__init__(*args, **kwargs)
        if course is not None:
            self.fields["section"].queryset = course.sections.all()


class CouponForm(forms.ModelForm):
    class Meta:
        model = Coupon
        fields = [
            "code", "discount_type", "value", "max_usage",
            "minimum_purchase", "expiry_date", "is_active",
        ]
        widgets = {"expiry_date": forms.DateTimeInput(attrs={"type": "datetime-local"})}


class SiteSettingForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        exclude = []
        widgets = {
            "footer_text": forms.Textarea(attrs={"rows": 2}),
            "payment_instructions": forms.Textarea(attrs={"rows": 4}),
            "seo_description": forms.Textarea(attrs={"rows": 2}),
            "address": forms.Textarea(attrs={"rows": 2}),
        }
