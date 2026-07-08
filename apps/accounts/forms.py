"""Authentication and profile forms."""
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Profile, Role, User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=False)
    become_instructor = forms.BooleanField(
        required=False, label="Register as an instructor"
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "username", "email", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.role = Role.INSTRUCTOR if self.cleaned_data.get("become_instructor") else Role.STUDENT
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    """Login by username or email."""

    username = forms.CharField(label="Username or Email")

    def clean(self):
        identifier = self.cleaned_data.get("username")
        if identifier and "@" in identifier:
            try:
                self.cleaned_data["username"] = User.objects.get(email__iexact=identifier).username
            except User.DoesNotExist:
                pass
        return super().clean()


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    phone = forms.CharField(max_length=30, required=False)
    avatar = forms.ImageField(required=False)

    class Meta:
        model = Profile
        fields = ("headline", "bio", "website", "facebook", "linkedin", "youtube", "country")
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user_id:
            user = self.instance.user
            self.fields["first_name"].initial = user.first_name
            self.fields["last_name"].initial = user.last_name
            self.fields["phone"].initial = user.phone

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.phone = self.cleaned_data["phone"]
        if self.cleaned_data.get("avatar"):
            user.avatar = self.cleaned_data["avatar"]
        if commit:
            user.save()
            profile.save()
        return profile
