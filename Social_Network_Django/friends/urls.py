from django.urls import path

from . import views

app_name = "friends"
urlpatterns = [
    path("", views.friends_list, name="list"),
    path("search/", views.search, name="search"),
    path("requests/", views.requests_page, name="requests"),
    path("send/<int:user_id>/", views.send, name="send"),
    path("accept/<int:request_id>/", views.accept, name="accept"),
    path("reject/<int:request_id>/", views.reject, name="reject"),
]
