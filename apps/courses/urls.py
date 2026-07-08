from django.urls import path

from . import views

app_name = "courses"

urlpatterns = [
    path("", views.CourseListView.as_view(), name="list"),
    path("<slug:slug>/", views.CourseDetailView.as_view(), name="detail"),
    path("<slug:slug>/review/", views.submit_review, name="submit_review"),
    path("<slug:slug>/watch/<int:lesson_id>/", views.watch_lesson, name="watch"),
    path(
        "<slug:slug>/lesson/<int:lesson_id>/complete/",
        views.toggle_lesson_complete,
        name="toggle_complete",
    ),
]
