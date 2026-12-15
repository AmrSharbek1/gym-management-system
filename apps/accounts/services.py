from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.contrib.auth import password_validation
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from django.db import transaction
from django.core.cache import cache
#تحقق هل البريد  محظور بترجع اي او لا
def is_login_blocked(email:str):
    email = email.strip().lower()
    cache_key = f'login_blocked_{email}'
    return cache.get(cache_key ,False)

def record_failed_login(email:str):
    email = email.strip().lower()

    attempts_key = f"login_attempts_{email}"
    blocked_key = f"login_blocked_{email}"

    attempts = cache.get(attempts_key, 0) + 1
    cache.set(attempts_key, attempts, timeout=900)
    if attempts >= 5:
        cache.set(blocked_key, True, timeout=900)
        cache.delete(attempts_key)

def reset_login_attempts(email: str):
    email = email.strip().lower()

    attempts_key = f"login_attempts_{email}"

    cache.delete(attempts_key)

@transaction.atomic
def employee_create(email: str, full_name: str, phone: str, initial_password: str):

    User = get_user_model()

    user = User(
        email=email.strip().lower(),
        full_name=full_name.strip(),
        phone=phone.strip(),
        is_active=True,
        role=User.Role.EMPLOYEE,
    )
    errors = {}
    try:
        user.full_clean(exclude=["password"])
    except ValidationError as e:
        errors.update(e.message_dict)

    try:
        password_validation.validate_password(initial_password, user)
    except ValidationError as e:
        errors["password"] = list(e.messages)

    if errors:
        raise ValidationError(errors)

    user.set_password(initial_password)
    user.save()
    return user

@transaction.atomic
def employee_update(user, email=None, full_name=None, phone=None):
    User = get_user_model()
    if user.role != User.Role.EMPLOYEE:
        raise ValidationError("User is not an employee.")
    if email is not None:
        user.email = email.strip().lower()
    if full_name is not None:
        user.full_name = full_name.strip()
    if phone is not None:
        user.phone = phone.strip()

    errors = {}

    try:
        user.full_clean(exclude=["password"])
    except ValidationError as e:
        errors.update(e.message_dict)

    if errors:
        raise ValidationError(errors)
    user.save()
    return user


@transaction.atomic
def employee_set_active(user, is_active: bool, performed_by):
    User = get_user_model()

    if user.role != User.Role.EMPLOYEE:
        raise ValidationError("User is not an employee.")
    if performed_by.role != User.Role.MANAGER:
        raise ValidationError("Only managers can change employee status.")

    if user.is_active == is_active:
        raise ValidationError({
            "is_active": "Employee already has this status."
        })

    user.is_active = is_active
    user.save(update_fields=["is_active", "updated_at"])

    if not is_active:
        user_logout_everywhere(user=user)

    from apps.core.models import AuditLog

    audit_log = AuditLog.objects.create(
        user=performed_by,
        entity_type="EMPLOYEE",
        entity_id=user.id,
        action="ACTIVATE" if is_active else "DEACTIVATE",
    )

    return audit_log


def user_logout_everywhere(*, user):
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)


@transaction.atomic
def user_password_change(user, current_password: str, new_password: str):
    if not user.check_password(current_password):
        raise ValidationError({"current_password": "The current password is incorrect."})
    errors = {}
    try:
        password_validation.validate_password(new_password, user)
    except ValidationError as e:
        errors.update({"password": list(e.messages)})

    if errors:
        raise ValidationError(errors)
    user.set_password(new_password)
    user.save(update_fields=["password"])
    user_logout_everywhere(user=user)

    return user