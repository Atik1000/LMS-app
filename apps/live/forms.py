from django import forms

from .models import LiveClass


class LiveClassForm(forms.ModelForm):
    class Meta:
        model = LiveClass
        fields = ["course", "title", "description", "provider",
                  "scheduled_at", "duration_minutes", "meeting_link"]
        widgets = {
            "scheduled_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "description": forms.Textarea(attrs={"rows": 3}),
            "meeting_link": forms.URLInput(
                attrs={"placeholder": "Leave blank to auto-generate a Google Meet link"}
            ),
        }
        help_texts = {
            "meeting_link": "Optional. If empty, a Google Meet link is generated automatically.",
        }

    def __init__(self, *args, instructor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["scheduled_at"].input_formats = ["%Y-%m-%dT%H:%M"]
        if instructor is not None and not instructor.is_admin:
            # Instructors can only attach a live class to their own courses.
            self.fields["course"].queryset = instructor.courses_taught.all()
