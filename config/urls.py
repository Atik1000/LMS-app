"""Root URL configuration."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include("apps.core.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("courses/", include("apps.courses.urls")),
    path("checkout/", include("apps.orders.urls")),
    path("payments/", include("apps.payments.urls")),
    path("student/", include("apps.students.urls")),
    path("live/", include("apps.live.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("certificates/", include("apps.certificates.urls")),
    path("notifications/", include("apps.notifications.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

# Branding for the Django admin
admin.site.site_header = "EduLMS Administration"
admin.site.site_title = "EduLMS Admin"
admin.site.index_title = "Management"
