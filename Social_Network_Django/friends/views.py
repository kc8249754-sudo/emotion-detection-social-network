from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import FriendRequest
from .services import FriendError, friends_of, relationship, respond, send_request

User = get_user_model()


@login_required
def search(request):
    q = request.GET.get("q", "").strip()
    results = []
    if q:
        users = (User.objects.filter(is_active=True, is_staff=False).exclude(pk=request.user.pk)
                 .filter(Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(username__icontains=q))
                 .select_related("profile")[:30])
        results = [(u, relationship(request.user, u)) for u in users]
    return render(request, "friends/search.html", {"q": q, "results": results})


@login_required
@require_POST
def send(request, user_id):
    target = get_object_or_404(User, pk=user_id, is_active=True, is_staff=False)
    try:
        send_request(request.user, target)
        messages.success(request, f"Friend request sent to {target.profile.display_name}.")
    except FriendError as exc:
        messages.error(request, str(exc))
    return redirect(request.POST.get("next") or "friends:requests")


@login_required
def requests_page(request):
    received = FriendRequest.objects.filter(receiver=request.user, status=FriendRequest.PENDING).select_related("sender__profile")
    sent = FriendRequest.objects.filter(sender=request.user).select_related("receiver__profile")
    return render(request, "friends/requests.html", {"received": received, "sent": sent})


def _respond(request, request_id, accept):
    req = get_object_or_404(FriendRequest, pk=request_id)
    try:
        respond(req, request.user, accept)
        messages.success(request, "Friend request " + ("accepted." if accept else "rejected."))
    except FriendError as exc:
        messages.error(request, str(exc))
    return redirect("friends:requests")


@login_required
@require_POST
def accept(request, request_id):
    return _respond(request, request_id, True)


@login_required
@require_POST
def reject(request, request_id):
    return _respond(request, request_id, False)


@login_required
def friends_list(request):
    return render(request, "friends/list.html", {"friends": friends_of(request.user)})
