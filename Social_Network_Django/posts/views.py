from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ai_services.cyberbullying_service import check_cyberbullying
from ai_services.emotion_service import detect_emotions
from ai_services.sentiment_service import analyze_sentiment
from ai_services._core import AIUnavailable

from .forms import CommentForm, PostForm
from .models import Comment, Post, PostEmotion, PostReaction
from .services import can_view_post, decorate_posts, feed_posts


def _first_error(form):
    for errs in form.errors.values():
        return errs[0]
    return "Invalid input."


def _viewable_post_or_404(user, post_id):
    post = get_object_or_404(Post.objects.select_related("user"), pk=post_id, user__is_active=True)
    if not can_view_post(user, post):
        raise Http404("Post not found")   # do not reveal private posts
    return post


def _back(request, post):
    nxt = request.POST.get("next", "")
    if nxt.startswith("/") and not nxt.startswith("//"):
        return redirect(nxt)
    return redirect("posts:detail", post_id=post.pk)


@login_required
def feed(request):
    tab = request.GET.get("tab", "all")
    if tab not in ("all", "mine", "friends"):
        tab = "all"
    page = Paginator(feed_posts(request.user, tab), 10).get_page(request.GET.get("page"))
    page.object_list = decorate_posts(page.object_list, request.user)
    return render(request, "posts/feed.html", {"page": page, "tab": tab, "post_form": PostForm(), "comment_form": CommentForm()})


@login_required
@require_POST
def create(request):
    form = PostForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, _first_error(form))
        return redirect("posts:feed")
    text, image = form.cleaned_data["post_content"], form.cleaned_data.get("image")
    try:   # AI first: never save a post whose analysis could not be produced
        emotions = detect_emotions(text)
        cb = check_cyberbullying(text)
    except AIUnavailable as exc:
        messages.error(request, f"Post not saved: AI analysis is unavailable. {exc}")
        return redirect("posts:feed")
    with transaction.atomic():
        post = Post.objects.create(user=request.user, post_content=text, image=image,
                                   cyberbullying_status=Post.FLAGGED if cb["label"] == "Flagged" else Post.SAFE,
                                   cyberbullying_score=cb["score"])
        PostEmotion.objects.bulk_create([PostEmotion(post=post, emotion_label=e["label"], emotion_score=e["score"]) for e in emotions])
    messages.success(request, "Post published.")
    return redirect("posts:feed")


@login_required
def detail(request, post_id):
    post = _viewable_post_or_404(request.user, post_id)
    post = decorate_posts([Post.objects.select_related("user", "user__profile").prefetch_related("emotions", "reactions", "comments__user__profile").get(pk=post.pk)], request.user)[0]
    return render(request, "posts/detail.html", {"post": post, "comment_form": CommentForm()})


@login_required
@require_POST
def delete(request, post_id):
    post = get_object_or_404(Post, pk=post_id, user=request.user)   # own posts only
    post.delete()
    messages.success(request, "Post deleted.")
    return redirect("posts:feed")


@login_required
@require_POST
def react(request, post_id):
    post = _viewable_post_or_404(request.user, post_id)
    rtype = request.POST.get("reaction_type")
    if rtype not in (PostReaction.LIKE, PostReaction.DISLIKE):
        messages.error(request, "Invalid reaction.")
        return _back(request, post)
    existing = PostReaction.objects.filter(post=post, user=request.user).first()
    if existing and existing.reaction_type == rtype:
        existing.delete()                       # clicking the active reaction removes it
    elif existing:
        existing.reaction_type = rtype          # Like <-> Dislike
        existing.save()
    else:
        PostReaction.objects.create(post=post, user=request.user, reaction_type=rtype)
    return _back(request, post)


@login_required
@require_POST
def add_comment(request, post_id):
    post = _viewable_post_or_404(request.user, post_id)
    form = CommentForm(request.POST)
    if not form.is_valid():
        messages.error(request, _first_error(form))
        return _back(request, post)
    text = form.cleaned_data["comment_text"]
    try:
        result = analyze_sentiment(text)
    except AIUnavailable as exc:
        messages.error(request, f"Comment not saved: sentiment analysis is unavailable. {exc}")
        return _back(request, post)
    except ValueError as exc:
        messages.error(request, str(exc))
        return _back(request, post)
    if result["label"] not in (Comment.POSITIVE, Comment.NEGATIVE, Comment.NEUTRAL):
        messages.error(request, "Sentiment model returned an unexpected label; comment not saved.")
        return _back(request, post)
    Comment.objects.create(post=post, user=request.user, comment_text=text, sentiment_label=result["label"], sentiment_score=result["score"])
    messages.success(request, "Comment added.")
    return _back(request, post)


@login_required
@require_POST
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, user=request.user)   # own comments only
    post = comment.post
    comment.delete()
    messages.success(request, "Comment deleted.")
    return _back(request, post)
