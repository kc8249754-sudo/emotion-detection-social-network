from django.urls import path

from . import views

app_name = "posts"
urlpatterns = [
    path("", views.feed, name="feed"),
    path("create/", views.create, name="create"),
    path("<int:post_id>/", views.detail, name="detail"),
    path("<int:post_id>/delete/", views.delete, name="delete"),
    path("<int:post_id>/react/", views.react, name="react"),
    path("<int:post_id>/comment/", views.add_comment, name="comment"),
    path("comment/<int:comment_id>/delete/", views.delete_comment, name="delete_comment"),
]
