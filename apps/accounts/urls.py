from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", views.CustomLoginView.as_view(), name="login"),
    path("logout/", views.CustomLogoutView.as_view(), name="logout"),
    path("redirect/", views.RedirectAfterLoginView.as_view(), name="redirect_after_login"),
    path("verify-email/<str:token>/", views.VerifyEmailView.as_view(), name="verify_email"),
    path("resend-verification/", views.resend_verification, name="resend_verification"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("password/change/", views.CustomPasswordChangeView.as_view(), name="password_change"),
    # Forgot password
    path("password/reset/", views.ForgotPasswordView.as_view(), name="password_reset"),
    path("password/reset/done/", views.ForgotPasswordDoneView.as_view(), name="password_reset_done"),
    path(
        "password/reset/confirm/<uidb64>/<token>/",
        views.ForgotPasswordConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "password/reset/complete/",
        views.ForgotPasswordCompleteView.as_view(),
        name="password_reset_complete",
    ),
]
