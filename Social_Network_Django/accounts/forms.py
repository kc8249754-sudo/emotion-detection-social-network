import re

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

User = get_user_model()
MOBILE_RE = re.compile(r"^\+?\d{7,14}$")


def validate_image(f):
    if f and f.size > settings.MAX_IMAGE_BYTES:
        raise ValidationError("Image must be smaller than 5 MB.")
    return f


class RegisterForm(forms.Form):
    username = forms.CharField(max_length=150, validators=[User.username_validator])
    name = forms.CharField(max_length=150, label="Full name")
    email = forms.EmailField()
    mobile = forms.CharField(max_length=15, label="Mobile number")
    password1 = forms.CharField(widget=forms.PasswordInput, label="Password")
    password2 = forms.CharField(widget=forms.PasswordInput, label="Confirm password")

    def clean_username(self):
        u = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=u).exists():
            raise ValidationError("This username is already taken.")
        return u

    def clean_email(self):
        e = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=e).exists():
            raise ValidationError("An account with this email already exists.")
        return e

    def clean_mobile(self):
        m = self.cleaned_data["mobile"].replace(" ", "").replace("-", "")
        if not MOBILE_RE.match(m):
            raise ValidationError("Enter a valid mobile number (7-14 digits, optional leading +).")
        return m

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords do not match.")
        elif p1:
            probe = User(username=data.get("username", ""), email=data.get("email", ""), first_name=data.get("name", ""))
            try:
                password_validation.validate_password(p1, probe)
            except ValidationError as exc:
                self.add_error("password1", exc)
        return data

    def save(self):
        d = self.cleaned_data
        user = User.objects.create_user(username=d["username"], email=d["email"], password=d["password1"], first_name=d["name"])
        user.profile.mobile = d["mobile"]
        user.profile.save()
        return user


class ProfileForm(forms.Form):
    name = forms.CharField(max_length=150, label="Full name")
    email = forms.EmailField()
    mobile = forms.CharField(max_length=15, label="Mobile number")
    bio = forms.CharField(max_length=300, required=False, widget=forms.Textarea(attrs={"rows": 3}))
    profile_image = forms.ImageField(required=False, validators=[validate_image])

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_email(self):
        e = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=e).exclude(pk=self.user.pk).exists():
            raise ValidationError("Another account already uses this email.")
        return e

    def clean_mobile(self):
        m = self.cleaned_data["mobile"].replace(" ", "").replace("-", "")
        if not MOBILE_RE.match(m):
            raise ValidationError("Enter a valid mobile number (7-14 digits, optional leading +).")
        return m

    def save(self):
        d, u = self.cleaned_data, self.user
        u.first_name, u.email = d["name"], d["email"]
        u.save()
        p = u.profile
        p.mobile, p.bio = d["mobile"], d["bio"]
        if d.get("profile_image"):
            p.profile_image = d["profile_image"]
        p.save()
        return u


class StaffAuthenticationForm(AuthenticationForm):
    """Used by the administrator login page: only staff accounts may sign in there."""
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise ValidationError("This login is for administrators only.", code="not_staff")
