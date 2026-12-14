from django.urls import path
from apps.accounts.apis import (
    UserLoginAPIView,
    UserPasswordChangeAPIView,
)

urlpatterns = [
    path("login/", UserLoginAPIView.as_view(), name="user-login"),
    path(
        "password/change/",
        UserPasswordChangeAPIView.as_view(),
        name="user-password-change",
    ),
]
