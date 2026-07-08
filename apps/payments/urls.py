from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("webhook/<str:gateway>/", views.gateway_webhook, name="webhook"),
]
