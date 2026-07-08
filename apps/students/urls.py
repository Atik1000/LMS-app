from django.urls import path

from . import views

app_name = "students"

urlpatterns = [
    path("dashboard/", views.StudentDashboardView.as_view(), name="dashboard"),
    path("my-courses/", views.MyCoursesView.as_view(), name="my_courses"),
    path("wishlist/", views.WishlistView.as_view(), name="wishlist"),
    path("wishlist/toggle/<slug:slug>/", views.toggle_wishlist, name="toggle_wishlist"),
    path("orders/", views.MyOrdersView.as_view(), name="orders"),
    path("certificates/", views.MyCertificatesView.as_view(), name="certificates"),
]
