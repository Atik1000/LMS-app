"""Tests for progress tracking and automatic certificate issuance."""
from decimal import Decimal

from django.test import TestCase

from apps.accounts.models import Role, User
from apps.certificates.models import Certificate
from apps.courses.models import Course, CourseStatus, Lesson, Section, VideoPrivacy
from apps.students.services import enroll_student, update_lesson_progress


class ProgressAndCertificateTests(TestCase):
    def setUp(self):
        self.instructor = User.objects.create_user(
            "teacher", "t@x.com", "pass12345", role=Role.INSTRUCTOR
        )
        self.student = User.objects.create_user(
            "stud", "s@x.com", "pass12345", role=Role.STUDENT
        )
        self.course = Course.objects.create(
            title="Course", instructor=self.instructor,
            status=CourseStatus.PUBLISHED, price=Decimal("100"),
        )
        self.section = Section.objects.create(course=self.course, title="M1")
        self.lessons = [
            Lesson.objects.create(
                section=self.section, title=f"L{i}", order=i,
                youtube_url="https://youtu.be/dQw4w9WgXcQ", privacy=VideoPrivacy.ENROLLED,
            )
            for i in range(1, 4)
        ]
        self.enrollment = enroll_student(self.student, self.course)

    def test_progress_percent_updates(self):
        update_lesson_progress(self.enrollment, self.lessons[0], completed=True)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.progress_percent, 33)
        self.assertFalse(self.enrollment.is_completed)

    def test_last_lesson_tracked(self):
        update_lesson_progress(self.enrollment, self.lessons[1], watch_percent=50)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.last_lesson_id, self.lessons[1].id)

    def test_completing_all_lessons_issues_certificate(self):
        for lesson in self.lessons:
            update_lesson_progress(self.enrollment, lesson, completed=True)
        self.enrollment.refresh_from_db()

        self.assertEqual(self.enrollment.progress_percent, 100)
        self.assertTrue(self.enrollment.is_completed)
        self.assertIsNotNone(self.enrollment.completed_at)
        self.assertTrue(
            Certificate.objects.filter(student=self.student, course=self.course).exists()
        )

    def test_enroll_is_idempotent(self):
        again = enroll_student(self.student, self.course)
        self.assertEqual(again.id, self.enrollment.id)
