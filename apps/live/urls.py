from django.urls import path

from . import views

app_name = "live"

urlpatterns = [
    # Instructor / admin
    path("manage/", views.LiveClassListView.as_view(), name="manage"),
    path("manage/new/", views.LiveClassCreateView.as_view(), name="create"),
    path("manage/<int:pk>/edit/", views.LiveClassUpdateView.as_view(), name="edit"),
    path("manage/<int:pk>/start/", views.start_class, name="start"),
    path("manage/<int:pk>/end/", views.end_class, name="end"),
    path("manage/<int:pk>/cancel/", views.cancel_class, name="cancel"),
    # Student
    path("my-classes/", views.MyLiveClassesView.as_view(), name="my_classes"),
    path("<int:pk>/join/", views.join_class, name="join"),
    path("<int:pk>/", views.join_class, name="detail"),
]
