from django.contrib.auth import get_user_model
from django.db.models import Q

User = get_user_model()

def employee_list(* ,  is_active = None , search = None):
    queryset = User.objects.filter(role = User.Role.EMPLOYEE)
    if is_active is not None :
        queryset = queryset.filter(is_active=is_active)
    if search :
        queryset = queryset.filter(
        Q(full_name__icontains=search)
        | Q(email__icontains=search)
        | Q(phone__icontains=search)
        )
    return queryset.order_by('-created_at')

def employee_get(*,employee_id):
    return User.objects.filter(id=employee_id, role = User.Role.EMPLOYEE).first()