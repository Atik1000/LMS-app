from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("<slug:slug>/", views.checkout, name="checkout"),
    path("success/<str:order_number>/", views.order_success, name="success"),
]
