from django.contrib.auth import password_validation
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404

from apps.accounts.models import User

from .models import Trainer


def _require_role(actor, role):
    if not actor.is_active or actor.role != role:
        raise PermissionDenied


def _validate_user(user, initial_password=None):
    user.email = user.email.strip().lower()
    errors = {}
    if initial_password is not None:
        try:
            password_validation.validate_password(initial_password, user)
        except ValidationError as error:
            errors["initial_password"] = list(error.messages)
    try:
        user.full_clean(exclude=["password"])
    except ValidationError as error:
        errors.update(error.message_dict)

    if errors:
        raise ValidationError(errors)


@transaction.atomic
def trainer_create(*, actor, full_name, email, phone, initial_password):
    _require_role(actor, User.Role.MANAGER)
    user = User(
        full_name=full_name.strip(),
        email=email,
        phone=phone.strip(),
        role=User.Role.TRAINER,
    )
    _validate_user(user, initial_password)
    user.set_password(initial_password)
    user.save()
    return Trainer.objects.create(user=user)
def _locked_trainers():
    return (
        Trainer.objects.select_related("user")
        .select_for_update()
        .filter(user__role=User.Role.TRAINER)
        .order_by("id")
    )


@transaction.atomic
def trainer_update(*, actor, trainer_id, full_name=None, email=None, phone=None):
    _require_role(actor, User.Role.MANAGER)
    trainer = get_object_or_404(_locked_trainers(), pk=trainer_id)
    user = trainer.user
    if full_name is not None:
        user.full_name = full_name.strip()
    if email is not None:
        user.email = email
    if phone is not None:
        user.phone = phone.strip()
    _validate_user(user)
    user.save()
    return trainer
