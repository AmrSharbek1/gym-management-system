from django.urls import path
from apps.accounts.apis import (
    UserLoginAPIView,
    UserPasswordChangeAPIView,
    EmployeeListAPIView,
    EmployeeCreateAPIView,
    EmployeeDetailAPIView,
    EmployeeUpdateAPIView,
    EmployeeDeactivateAPIView,
    EmployeeReactivateAPIView,
)

urlpatterns = [
    path("login/", UserLoginAPIView.as_view(), name="user-login"),
    path(
        "password/change/",
        UserPasswordChangeAPIView.as_view(),
        name="user-password-change",
    ),
    path(
        "employees/",
        EmployeeListAPIView.as_view(),
        name="employee-list",
    ),
    path(
        "employees/create/",
        EmployeeCreateAPIView.as_view(),
        name="employee-create",
    ),
    path(
        "employees/<int:employee_id>/",
        EmployeeDetailAPIView.as_view(),
        name="employee-detail",
    ),
    path(
        "employees/<int:employee_id>/",
        EmployeeUpdateAPIView.as_view(),
        name="employee-update",
    ),
    path(
        "employees/<int:employee_id>/deactivation/",
        EmployeeDeactivateAPIView.as_view(),
        name="employee-deactivate",
    ),
    path(
        "employees/<int:employee_id>/reactivation/",
        EmployeeReactivateAPIView.as_view(),
        name="employee-reactivate",
    ),
]
