from collections import Counter

from django.db.models import Q

from friends.services import friend_ids

from .models import Comment, Post, PostReaction


def visible_user_ids(user):
    """Own posts + accepted friends' posts (friendship is mutual)."""
    return friend_ids(user) | {user.id}


def can_view_post(user, post):
    return post.user_id in visible_user_ids(user)


def _base_qs():
    return (Post.objects.select_related("user", "user__profile")
            .prefetch_related("emotions", "reactions", "comments__user__profile"))


def feed_posts(user, tab="all"):
    if tab == "mine":
        ids = {user.id}
    elif tab == "friends":
        ids = friend_ids(user)
    else:
        ids = visible_user_ids(user)
    return _base_qs().filter(user_id__in=ids, user__is_active=True)


def posts_by_user(target):
    return _base_qs().filter(user=target)


def decorate_posts(posts, user):
    """Attach display data (counts, emotions, chart values, my reaction) to each post."""
    out = list(posts)
    for p in out:
        reactions = list(p.reactions.all())
        p.like_count = sum(1 for r in reactions if r.reaction_type == PostReaction.LIKE)
        p.dislike_count = sum(1 for r in reactions if r.reaction_type == PostReaction.DISLIKE)
        p.my_reaction = next((r.reaction_type for r in reactions if r.user_id == user.id), None)
        counts = Counter(c.sentiment_label for c in p.comments.all())
        p.sentiment_counts = {k: counts.get(k, 0) for k in (Comment.POSITIVE, Comment.NEGATIVE, Comment.NEUTRAL)}
        p.chart_data = [p.sentiment_counts[Comment.POSITIVE], p.sentiment_counts[Comment.NEGATIVE], p.sentiment_counts[Comment.NEUTRAL]]
        p.comment_total = sum(p.chart_data)
        p.emotion_list = list(p.emotions.all())
    return out
