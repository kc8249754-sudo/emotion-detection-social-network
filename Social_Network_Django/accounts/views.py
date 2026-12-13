from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import get_object_or_404, redirect, render

from friends.services import relationship
from posts.services import decorate_posts, posts_by_user

from .forms import ProfileForm, RegisterForm

User = get_user_model()


class UserLoginView(LoginView):
    template_name = "registration/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        url = self.get_redirect_url()
        if url:
            return url
        from django.urls import reverse
        return reverse("administration:dashboard") if self.request.user.is_staff else reverse("posts:feed")


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome! Your account has been created.")
        return redirect("posts:feed")
    return render(request, "registration/register.html", {"form": form})


@login_required
def profile(request, username=None):
    target = get_object_or_404(User, username=username, is_active=True) if username else request.user
    rel = relationship(request.user, target)
    posts = []
    if rel in ("self", "friends"):
        posts = decorate_posts(posts_by_user(target), request.user)
    return render(request, "users/profile.html", {"target": target, "rel": rel, "posts": posts})


@login_required
def profile_edit(request):
    initial = {"name": request.user.first_name, "email": request.user.email,
               "mobile": request.user.profile.mobile, "bio": request.user.profile.bio}
    form = ProfileForm(request.POST or None, request.FILES or None, initial=initial, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("accounts:profile")
    return render(request, "users/profile_edit.html", {"form": form})
