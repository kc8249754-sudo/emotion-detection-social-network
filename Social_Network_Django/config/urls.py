from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect, render
from django.urls import include, path


def home(request):
    if request.user.is_authenticated:
        return redirect("administration:dashboard" if request.user.is_staff else "posts:feed")
    return render(request, "home.html")


urlpatterns = [
    path("", home, name="home"),
    path("accounts/", include("accounts.urls")),
    path("friends/", include("friends.urls")),
    path("posts/", include("posts.urls")),
    path("manage/", include("administration.urls")),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
