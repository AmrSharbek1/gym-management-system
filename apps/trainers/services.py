from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404

from apps.accounts.models import User
from .exceptions import DuplicateResource
from .models import Trainer


def _require_role(actor, role):
    if not actor.is_active or actor.role != role:
        raise PermissionDenied


def _save_user(user):
    user.email = user.email.strip().lower()
    user.full_clean(exclude=["password"], validate_unique=False)
    try:
        with transaction.atomic():
            user.save()
    except IntegrityError:
        if (
            User.objects.exclude(pk=user.pk)
            .filter(Q(email=user.email) | Q(phone=user.phone))
            .exists()
        ):
            raise DuplicateResource("Email or phone already exists.")
        raise


@transaction.atomic
def trainer_create(*, actor, full_name, email, phone, initial_password):
    _require_role(actor, User.Role.MANAGER)
    user = User(full_name=full_name, email=email, phone=phone, role=User.Role.TRAINER)
    validate_password(initial_password, user)
    user.set_password(initial_password)
    _save_user(user)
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
        user.full_name = full_name
    if email is not None:
        user.email = email
    if phone is not None:
        user.phone = phone
    _save_user(user)
    return trainer
