"""Friendship rules. Friendships are derived from ACCEPTED requests and are mutual."""
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.db import transaction

from .models import FriendRequest

User = get_user_model()


class FriendError(Exception):
    pass


def accepted_requests(user):
    return FriendRequest.objects.filter(Q(sender=user) | Q(receiver=user), status=FriendRequest.ACCEPTED)


def friend_ids(user):
    ids = set()
    for s, r in accepted_requests(user).values_list("sender_id", "receiver_id"):
        ids.add(r if s == user.id else s)
    return ids


def friends_of(user):
    return User.objects.filter(id__in=friend_ids(user), is_active=True).select_related("profile").order_by("first_name", "username")


def are_friends(a, b):
    return b.id in friend_ids(a)


def relationship(user, other):
    """'self' | 'friends' | 'sent' | 'received' | 'none' (rejected counts as none)."""
    if user.id == other.id:
        return "self"
    if are_friends(user, other):
        return "friends"
    if FriendRequest.objects.filter(sender=user, receiver=other, status=FriendRequest.PENDING).exists():
        return "sent"
    if FriendRequest.objects.filter(sender=other, receiver=user, status=FriendRequest.PENDING).exists():
        return "received"
    return "none"


@transaction.atomic
def send_request(sender, receiver):
    if sender.id == receiver.id:
        raise FriendError("You cannot send a friend request to yourself.")
    if not receiver.is_active or not sender.is_active:
        raise FriendError("This user is not available.")
    rel = relationship(sender, receiver)
    if rel == "friends":
        raise FriendError("You are already friends.")
    if rel == "sent":
        raise FriendError("A friend request is already pending.")
    if rel == "received":
        raise FriendError("This user already sent you a request - accept it from your requests page.")
    req, created = FriendRequest.objects.get_or_create(sender=sender, receiver=receiver)
    if not created:  # previously rejected: allow re-sending by resetting the same row (no duplicates)
        req.status = FriendRequest.PENDING
        req.save(update_fields=["status"])
    return req


def respond(request_obj, user, accept):
    if request_obj.receiver_id != user.id:
        raise FriendError("Only the receiver can respond to a request.")
    if request_obj.status != FriendRequest.PENDING:
        raise FriendError("This request has already been answered.")
    request_obj.status = FriendRequest.ACCEPTED if accept else FriendRequest.REJECTED
    request_obj.save(update_fields=["status"])
    return request_obj
