from django.urls import path
from apps.accounts.apis import (


    EmployeeListAPIView,
    EmployeeCreateAPIView,
    EmployeeDetailAPIView,
    EmployeeUpdateAPIView,
    EmployeeDeactivateAPIView,
    EmployeeReactivateAPIView,
)

urlpatterns = [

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
        "employees/<int:employee_id>/update/",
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
