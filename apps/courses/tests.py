"""Tests for course pricing, YouTube storage and lesson access control."""
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.courses.models import (
    Course, CourseStatus, Lesson, Section, VideoPrivacy,
)
from apps.students.services import enroll_student


class CourseModelTests(TestCase):
    def setUp(self):
        self.instructor = User.objects.create_user(
            "teacher", "t@x.com", "pass12345", role=Role.INSTRUCTOR
        )

    def test_current_price_uses_discount(self):
        course = Course.objects.create(
            title="C1", instructor=self.instructor,
            price=Decimal("1000"), discount_price=Decimal("600"),
        )
        self.assertEqual(course.current_price, Decimal("600"))
        self.assertTrue(course.has_discount)
        self.assertEqual(course.discount_percent, 40)

    def test_slug_auto_generated_and_unique(self):
        a = Course.objects.create(title="Same Title", instructor=self.instructor)
        b = Course.objects.create(title="Same Title", instructor=self.instructor)
        self.assertNotEqual(a.slug, b.slug)

    def test_lesson_stores_youtube_id(self):
        course = Course.objects.create(title="C2", instructor=self.instructor)
        section = Section.objects.create(course=course, title="M1")
        lesson = Lesson.objects.create(
            section=section, title="L1",
            youtube_url="https://youtu.be/dQw4w9WgXcQ",
        )
        self.assertEqual(lesson.youtube_id, "dQw4w9WgXcQ")
        self.assertIn("dQw4w9WgXcQ", lesson.embed_url)


class LessonAccessControlTests(TestCase):
    """The security core — enrollment is verified on every lesson."""

    def setUp(self):
        self.instructor = User.objects.create_user(
            "teacher", "t@x.com", "pass12345", role=Role.INSTRUCTOR
        )
        self.student = User.objects.create_user(
            "stud", "s@x.com", "pass12345", role=Role.STUDENT
        )
        self.other = User.objects.create_user(
            "other", "o@x.com", "pass12345", role=Role.STUDENT
        )
        self.course = Course.objects.create(
            title="Guarded", instructor=self.instructor,
            status=CourseStatus.PUBLISHED, price=Decimal("500"),
        )
        self.section = Section.objects.create(course=self.course, title="M1")
        self.preview = Lesson.objects.create(
            section=self.section, title="Preview", order=1,
            youtube_url="https://youtu.be/dQw4w9WgXcQ", privacy=VideoPrivacy.PREVIEW,
        )
        self.locked = Lesson.objects.create(
            section=self.section, title="Locked", order=2,
            youtube_url="https://youtu.be/dQw4w9WgXcQ", privacy=VideoPrivacy.ENROLLED,
        )
        self.hidden = Lesson.objects.create(
            section=self.section, title="Hidden", order=3, privacy=VideoPrivacy.HIDDEN,
        )

    def test_preview_accessible_to_anyone(self):
        self.assertTrue(self.preview.can_access(self.other))

    def test_locked_denied_without_enrollment(self):
        self.assertFalse(self.locked.can_access(self.other))

    def test_locked_allowed_after_enrollment(self):
        enroll_student(self.student, self.course)
        self.assertTrue(self.locked.can_access(self.student))

    def test_hidden_denied_to_students_allowed_to_owner(self):
        enroll_student(self.student, self.course)
        self.assertFalse(self.hidden.can_access(self.student))
        self.assertTrue(self.hidden.can_access(self.instructor))

    def test_watch_view_redirects_unenrolled(self):
        self.client.login(username="other", password="pass12345")
        url = reverse("courses:watch", args=[self.course.slug, self.locked.id])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)  # sent to buy page

    def test_watch_view_serves_enrolled(self):
        enroll_student(self.student, self.course)
        self.client.login(username="stud", password="pass12345")
        url = reverse("courses:watch", args=[self.course.slug, self.locked.id])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
