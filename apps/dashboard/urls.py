from django.urls import path

from . import reports, views

app_name = "dashboard"

urlpatterns = [
    path("", views.DashboardHomeView.as_view(), name="home"),

    # Courses
    path("courses/", views.CourseListDashView.as_view(), name="courses"),
    path("courses/new/", views.CourseCreateView.as_view(), name="course_create"),
    path("courses/<int:pk>/edit/", views.CourseUpdateView.as_view(), name="course_edit"),
    path("courses/<int:pk>/delete/", views.CourseDeleteView.as_view(), name="course_delete"),
    path("courses/<int:pk>/curriculum/", views.CourseCurriculumView.as_view(), name="course_curriculum"),

    # Sections & lessons
    path("courses/<int:pk>/section/add/", views.SectionCreateView.as_view(), name="section_add"),
    path("section/<int:pk>/delete/", views.SectionDeleteView.as_view(), name="section_delete"),
    path("courses/<int:pk>/lesson/add/", views.LessonCreateView.as_view(), name="lesson_add"),
    path("lesson/<int:pk>/edit/", views.LessonUpdateView.as_view(), name="lesson_edit"),
    path("lesson/<int:pk>/delete/", views.LessonDeleteView.as_view(), name="lesson_delete"),

    # Categories
    path("categories/", views.CategoryListView.as_view(), name="categories"),
    path("categories/new/", views.CategoryCreateView.as_view(), name="category_create"),
    path("categories/<int:pk>/edit/", views.CategoryUpdateView.as_view(), name="category_edit"),
    path("categories/<int:pk>/delete/", views.CategoryDeleteView.as_view(), name="category_delete"),

    # Students / Orders / Payments
    path("students/", views.StudentListView.as_view(), name="students"),
    path("orders/", views.OrderListView.as_view(), name="orders"),
    path("payments/", views.PaymentListView.as_view(), name="payments"),
    path("payments/<int:pk>/approve/", views.PaymentApproveView.as_view(), name="payment_approve"),
    path("payments/<int:pk>/reject/", views.PaymentRejectView.as_view(), name="payment_reject"),

    # Coupons
    path("coupons/", views.CouponListView.as_view(), name="coupons"),
    path("coupons/new/", views.CouponCreateView.as_view(), name="coupon_create"),
    path("coupons/<int:pk>/edit/", views.CouponUpdateView.as_view(), name="coupon_edit"),
    path("coupons/<int:pk>/delete/", views.CouponDeleteView.as_view(), name="coupon_delete"),

    # Reviews
    path("reviews/", views.ReviewModerationView.as_view(), name="reviews"),
    path("reviews/<int:pk>/approve/", views.ReviewApproveView.as_view(), name="review_approve"),

    # Settings & reports
    path("settings/", views.SettingsView.as_view(), name="settings"),
    path("reports/", views.ReportsView.as_view(), name="reports"),
    path("reports/export/csv/", reports.ExportOrdersCSV.as_view(), name="export_csv"),
    path("reports/export/excel/", reports.ExportOrdersExcel.as_view(), name="export_excel"),
    path("reports/export/pdf/", reports.ExportOrdersPDF.as_view(), name="export_pdf"),
]
