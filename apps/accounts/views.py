"""Authentication views (CBV-based)."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordChangeView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from apps.notifications.services import notify
from .forms import LoginForm, ProfileForm, RegisterForm
from .models import EmailVerification, Profile


class RegisterView(CreateView):
    template_name = "accounts/register.html"
    form_class = RegisterForm
    success_url = reverse_lazy("accounts:login")

    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.object
        # Issue an email-verification token (console email backend in dev).
        token = EmailVerification.issue(user)
        verify_url = self.request.build_absolute_uri(
            reverse_lazy("accounts:verify_email", kwargs={"token": token.token})
        )
        notify(
            user,
            title="Verify your email",
            message=f"Welcome to the LMS! Verify your email: {verify_url}",
            email=True,
        )
        messages.success(
            self.request,
            "Account created! Check your email to verify your account, then log in.",
        )
        return response


class CustomLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


class CustomLogoutView(LogoutView):
    pass


class VerifyEmailView(TemplateView):
    template_name = "accounts/verify_email.html"

    def get(self, request, token, *args, **kwargs):
        verification = get_object_or_404(EmailVerification, token=token)
        if verification.is_valid:
            user = verification.user
            user.is_email_verified = True
            user.save(update_fields=["is_email_verified"])
            verification.is_used = True
            verification.save(update_fields=["is_used"])
            messages.success(request, "Email verified successfully. You can now log in.")
            self.extra_context = {"verified": True}
        else:
            messages.error(request, "This verification link is invalid or has expired.")
            self.extra_context = {"verified": False}
        return super().get(request, *args, **kwargs)


class RedirectAfterLoginView(LoginRequiredMixin, TemplateView):
    """Send each user to the right home after login based on role."""

    def get(self, request, *args, **kwargs):
        user = request.user
        if user.is_admin or user.is_instructor:
            return redirect("dashboard:home")
        return redirect("students:dashboard")


class ProfileView(LoginRequiredMixin, UpdateView):
    template_name = "accounts/profile.html"
    form_class = ProfileForm
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile

    def form_valid(self, form):
        messages.success(self.request, "Profile updated.")
        return super().form_valid(form)


class CustomPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        messages.success(self.request, "Password changed successfully.")
        return super().form_valid(form)


# --- Password reset (forgot password) flow --------------------------------
class ForgotPasswordView(PasswordResetView):
    template_name = "accounts/password_reset.html"
    email_template_name = "accounts/password_reset_email.html"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class ForgotPasswordDoneView(PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class ForgotPasswordConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")


class ForgotPasswordCompleteView(PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"


@login_required
def resend_verification(request):
    user = request.user
    if user.is_email_verified:
        messages.info(request, "Your email is already verified.")
    else:
        token = EmailVerification.issue(user)
        verify_url = request.build_absolute_uri(
            reverse_lazy("accounts:verify_email", kwargs={"token": token.token})
        )
        notify(user, "Verify your email", f"Verify your email: {verify_url}", email=True)
        messages.success(request, "Verification email re-sent.")
    return redirect("accounts:profile")
