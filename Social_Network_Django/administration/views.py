from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.forms import StaffAuthenticationForm
from ai_services.models import MLModel
from ai_services.status import artifact_status
from posts.models import Comment, Post

User = get_user_model()
staff_required = user_passes_test(lambda u: u.is_active and u.is_staff, login_url="administration:login")


class AdminLoginView(LoginView):
    template_name = "administration/login.html"
    authentication_form = StaffAuthenticationForm
    redirect_authenticated_user = False

    def get_success_url(self):
        return self.get_redirect_url() or "/manage/"


@staff_required
def dashboard(request):
    ctx = {
        "total_users": User.objects.filter(is_staff=False).count(),
        "total_posts": Post.objects.count(),
        "total_comments": Comment.objects.count(),
        "flagged_posts": Post.objects.filter(cyberbullying_status=Post.FLAGGED).count(),
        "artifact_status": artifact_status(),
        "ml_models": MLModel.objects.all(),
    }
    return render(request, "administration/dashboard.html", ctx)


def _post_qs():
    return (Post.objects.select_related("user", "user__profile").prefetch_related("emotions"))


@staff_required
def posts_list(request):
    q = request.GET.get("q", "").strip()
    qs = _post_qs()
    if q:
        qs = qs.filter(Q(post_content__icontains=q) | Q(user__username__icontains=q) | Q(user__first_name__icontains=q))
    return render(request, "administration/posts.html", {"page": Paginator(qs, 15).get_page(request.GET.get("page")), "q": q, "flagged_only": False})


@staff_required
def flagged_list(request):
    qs = _post_qs().filter(cyberbullying_status=Post.FLAGGED).order_by("-cyberbullying_score", "-posted_date")
    return render(request, "administration/posts.html", {"page": Paginator(qs, 15).get_page(request.GET.get("page")), "q": "", "flagged_only": True})


@staff_required
def post_detail(request, post_id):
    post = get_object_or_404(_post_qs().prefetch_related("comments__user"), pk=post_id)
    return render(request, "administration/post_detail.html", {"post": post})


@staff_required
@require_POST
def post_delete(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    was_flagged = post.cyberbullying_status == Post.FLAGGED
    post.delete()
    messages.success(request, "Post deleted.")
    return redirect("administration:flagged" if was_flagged and request.POST.get("from") == "flagged" else "administration:posts")


@staff_required
def users_list(request):
    q = request.GET.get("q", "").strip()
    qs = User.objects.filter(is_staff=False).select_related("profile").annotate(n_posts=Count("posts", distinct=True))
    if q:
        qs = qs.filter(Q(username__icontains=q) | Q(first_name__icontains=q) | Q(email__icontains=q) | Q(profile__mobile__icontains=q))
    return render(request, "administration/users.html", {"page": Paginator(qs.order_by("-date_joined"), 15).get_page(request.GET.get("page")), "q": q})


@staff_required
def user_detail(request, user_id):
    target = get_object_or_404(User.objects.select_related("profile"), pk=user_id, is_staff=False)
    return render(request, "administration/user_detail.html", {
        "target": target, "n_posts": target.posts.count(), "n_comments": target.comments.count(),
        "n_flagged": target.posts.filter(cyberbullying_status=Post.FLAGGED).count(),
        "recent_posts": target.posts.order_by("-posted_date")[:5]})


def _set_active(request, user_id, active):
    target = get_object_or_404(User, pk=user_id, is_staff=False)   # administrators cannot be deactivated here
    target.is_active = active
    target.save(update_fields=["is_active"])
    messages.success(request, f"{target.username} {'activated' if active else 'deactivated'}.")
    return redirect("administration:user_detail", user_id=target.pk)


@staff_required
@require_POST
def user_activate(request, user_id):
    return _set_active(request, user_id, True)


@staff_required
@require_POST
def user_deactivate(request, user_id):
    return _set_active(request, user_id, False)
