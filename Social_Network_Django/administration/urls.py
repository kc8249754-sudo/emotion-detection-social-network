from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "administration"
urlpatterns = [
    path("login/", views.AdminLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(next_page="/manage/login/"), name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("posts/", views.posts_list, name="posts"),
    path("posts/<int:post_id>/", views.post_detail, name="post_detail"),
    path("posts/<int:post_id>/delete/", views.post_delete, name="post_delete"),
    path("flagged/", views.flagged_list, name="flagged"),
    path("users/", views.users_list, name="users"),
    path("users/<int:user_id>/", views.user_detail, name="user_detail"),
    path("users/<int:user_id>/activate/", views.user_activate, name="user_activate"),
    path("users/<int:user_id>/deactivate/", views.user_deactivate, name="user_deactivate"),
]
