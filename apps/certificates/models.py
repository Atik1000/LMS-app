"""Certificate model — issued on course completion."""
from django.conf import settings
from django.db import models
from django.urls import reverse

from apps.common.models import TimeStampedModel
from apps.common.utils import generate_code
from apps.courses.models import Course


class Certificate(TimeStampedModel):
    certificate_id = models.CharField(max_length=24, unique=True, db_index=True, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="certificates"
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="certificates")
    issued_on = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = ("student", "course")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.certificate_id} — {self.student}"

    def save(self, *args, **kwargs):
        if not self.certificate_id:
            self.certificate_id = generate_code(prefix="CERT-", length=10)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("certificates:verify", kwargs={"certificate_id": self.certificate_id})

    @property
    def verify_url(self):
        return self.get_absolute_url()
