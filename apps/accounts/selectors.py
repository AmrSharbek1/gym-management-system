from django.contrib.auth import get_user_model
User = get_user_model()

def employee_list():
    return User.objects.filter(role=User.Role.EMPLOYEE).order_by('-created_at')

def employee_get(*,employee_id):
    return User.objects.filter(id=employee_id, role = User.Role.EMPLOYEE).first()