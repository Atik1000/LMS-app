"""Seed the LMS with demo data for local development.

Usage:  python manage.py seed_demo
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.core.models import FAQ, Page, SiteSetting
from apps.courses.models import (
    Category, Course, CourseLevel, CourseStatus, Lesson, Section, VideoPrivacy,
)
from apps.orders.models import Coupon


class Command(BaseCommand):
    help = "Seed demo data (users, categories, courses, lessons, coupons, pages)."

    def handle(self, *args, **options):
        self.stdout.write("Seeding demo data…")

        # --- Site settings ---
        site = SiteSetting.load()
        site.site_name = "EduLMS"
        site.tagline = "Learn practical skills with expert-led video courses."
        site.contact_email = "hello@edulms.local"
        site.contact_phone = "+880 1700-000000"
        site.save()

        # --- Users ---
        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@edulms.local", "role": Role.ADMIN,
                      "is_staff": True, "is_superuser": True, "is_email_verified": True,
                      "first_name": "Site", "last_name": "Admin"},
        )
        if created:
            admin.set_password("admin12345")
            admin.save()

        instructor, created = User.objects.get_or_create(
            username="instructor",
            defaults={"email": "instructor@edulms.local", "role": Role.INSTRUCTOR,
                      "is_email_verified": True, "first_name": "Jane", "last_name": "Doe"},
        )
        if created:
            instructor.set_password("teach12345")
            instructor.save()

        student, created = User.objects.get_or_create(
            username="student",
            defaults={"email": "student@edulms.local", "role": Role.STUDENT,
                      "is_email_verified": True, "first_name": "John", "last_name": "Smith"},
        )
        if created:
            student.set_password("learn12345")
            student.save()

        # --- Categories ---
        cats = {}
        for name, icon in [
            ("Programming", "bi-code-slash"), ("Design", "bi-palette"),
            ("Business", "bi-briefcase"), ("Marketing", "bi-megaphone"),
        ]:
            cats[name], _ = Category.objects.get_or_create(name=name, defaults={"icon": icon})

        # --- Courses ---
        demo_courses = [
            {
                "title": "Python for Beginners",
                "subtitle": "Master Python programming from scratch",
                "category": cats["Programming"], "price": Decimal("1500"),
                "discount_price": Decimal("999"), "level": CourseLevel.BEGINNER,
                "featured": True,
                "outcomes": "Understand Python syntax\nBuild real projects\nWork with data structures\nWrite clean code",
                "requirements": "A computer with internet\nNo prior experience needed",
            },
            {
                "title": "Modern Web Development",
                "subtitle": "HTML, CSS, JavaScript and beyond",
                "category": cats["Programming"], "price": Decimal("2500"),
                "discount_price": Decimal("1799"), "level": CourseLevel.INTERMEDIATE,
                "featured": True,
                "outcomes": "Build responsive websites\nMaster JavaScript\nDeploy web apps",
                "requirements": "Basic computer skills",
            },
            {
                "title": "UI/UX Design Fundamentals",
                "subtitle": "Design beautiful, usable interfaces",
                "category": cats["Design"], "price": Decimal("2000"),
                "level": CourseLevel.ALL, "featured": False,
                "outcomes": "Design principles\nFigma mastery\nUser research",
                "requirements": "None",
            },
        ]

        sample_videos = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/kqtD5dpn9C8",
            "https://www.youtube.com/watch?v=rfscVS0vtbw",
        ]

        for data in demo_courses:
            course, created = Course.objects.get_or_create(
                title=data["title"],
                defaults={
                    "subtitle": data["subtitle"],
                    "description": f"This is a comprehensive course on {data['title']}. "
                    "You'll learn everything step by step with hands-on video lessons.",
                    "instructor": instructor,
                    "category": data["category"],
                    "price": data["price"],
                    "discount_price": data.get("discount_price"),
                    "level": data["level"],
                    "duration": "8h 30m",
                    "status": CourseStatus.PUBLISHED,
                    "is_featured": data["featured"],
                    "outcomes": data["outcomes"],
                    "requirements": data["requirements"],
                    "tags": "python, coding, beginner",
                },
            )
            if created:
                for s_idx in range(1, 3):
                    section = Section.objects.create(
                        course=course, title=f"Module {s_idx}", order=s_idx
                    )
                    for l_idx in range(1, 4):
                        Lesson.objects.create(
                            section=section,
                            title=f"Lesson {s_idx}.{l_idx}",
                            order=l_idx,
                            duration="10:24",
                            youtube_url=sample_videos[(l_idx - 1) % len(sample_videos)],
                            # First lesson of the first module is a free preview.
                            is_preview=(s_idx == 1 and l_idx == 1),
                            privacy=VideoPrivacy.PREVIEW if (s_idx == 1 and l_idx == 1)
                            else VideoPrivacy.ENROLLED,
                            description="In this lesson we cover the key concepts with examples.",
                        )
                self.stdout.write(f"  ✓ Created course: {course.title}")

        # --- Coupon ---
        Coupon.objects.get_or_create(
            code="WELCOME20",
            defaults={"discount_type": Coupon.DiscountType.PERCENT, "value": Decimal("20"),
                      "max_usage": 100, "expiry_date": timezone.now() + timezone.timedelta(days=90)},
        )

        # --- Flat pages & FAQs ---
        Page.objects.get_or_create(slug="privacy-policy", defaults={
            "title": "Privacy Policy",
            "content": "We respect your privacy. This demo privacy policy explains how we handle your data.",
        })
        Page.objects.get_or_create(slug="terms", defaults={
            "title": "Terms of Service",
            "content": "By using this platform you agree to these demo terms of service.",
        })
        for q, a in [
            ("How do I access a course after buying?", "Once your payment is approved, the course appears in 'My Courses'."),
            ("Can I get a refund?", "Refund policies are set by the platform. Contact support for help."),
            ("Do I get a certificate?", "Yes! Complete all lessons to earn a verifiable certificate."),
        ]:
            FAQ.objects.get_or_create(question=q, defaults={"answer": a})

        self.stdout.write(self.style.SUCCESS(
            "\nDone! Demo accounts:\n"
            "  Admin      → admin / admin12345\n"
            "  Instructor → instructor / teach12345\n"
            "  Student    → student / learn12345\n"
        ))
