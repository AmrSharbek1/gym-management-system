from django.contrib.auth import password_validation
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from apps.accounts.models import User
from apps.accounts.services import user_logout_everywhere
from apps.core.models import AuditLog
from apps.trainees.models import Trainee
from.models import Trainer, TrainerAssignment, TrainerDeactivationRequest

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

def _pending(trainer):
    return trainer.deactivation_requests.filter(completed_at=None)


def _require_available(trainer):
    if not trainer.user.is_active or _pending(trainer).exists():
        raise ValidationError(
            "Trainer is inactive or pending reassignment.", code="state_conflict"
        )

@transaction.atomic
def trainer_assign(*, trainee, trainer_id):
    trainer = get_object_or_404(_locked_trainers(), pk=trainer_id)
    _require_available(trainer)
    trainee = get_object_or_404(Trainee.objects.select_for_update(), pk=trainee.pk)
    if trainee.trainer_assignments.filter(ended_at=None).exists():
        raise ValidationError("Trainee already has a trainer.", code="state_conflict")
    return TrainerAssignment.objects.create(trainee=trainee, trainer=trainer)

def _assignments(trainer):
    return (
        trainer.trainee_assignments.select_for_update()
        .filter(ended_at=None)
        .order_by("id")
    )

def _assignments(trainer):
    return (
        trainer.trainee_assignments.select_for_update()
        .filter(ended_at=None)
        .order_by("id")
    )
def _set_active(trainer, actor, active):
    user = trainer.user
    user.is_active = active
    user.save(update_fields=["is_active", "updated_at"])
    if not active:
        user_logout_everywhere(user=user)
    return AuditLog.objects.create(
        user=actor,
        entity_type="TRAINER",
        entity_id=trainer.id,
        action="ACTIVATE" if active else "DEACTIVATE",
    )
@transaction.atomic
def trainer_deactivation_request(*, trainer_id, actor):
    _require_role(actor, User.Role.MANAGER)
    trainer = get_object_or_404(_locked_trainers(), pk=trainer_id)
    _require_available(trainer)
    ids = list(_assignments(trainer).values_list("id", flat=True))
    workflow = TrainerDeactivationRequest.objects.create(
        trainer=trainer, requested_by=actor, assignment_ids=ids
    )
    if not ids:
        workflow.completed_at = _set_active(trainer, actor, False).created_at
        workflow.save(update_fields=["completed_at"])
    return dict(
        trainer_id=trainer.id,
        deactivation_status="PENDING_REASSIGNMENT" if ids else "DEACTIVATED",
        assigned_trainee_count=len(ids),
        requested_at=workflow.requested_at,
        requested_by=actor.id,
    )
@transaction.atomic
def trainer_reassign(*, trainer_id, replacement_trainer_id, actor):
    _require_role(actor, User.Role.EMPLOYEE)
    if trainer_id == replacement_trainer_id:
        raise ValidationError({"replacement_trainer_id": "Choose a different trainer."})
    trainers = {
        t.id: t
        for t in _locked_trainers().filter(pk__in=[trainer_id, replacement_trainer_id])
    }
    if len(trainers) != 2:
        raise Http404
    outgoing = trainers[trainer_id]
    replacement = trainers[replacement_trainer_id]
    _require_available(replacement)
    workflow = (
        _pending(outgoing)
        .select_for_update()
        .filter(requested_by__role=User.Role.MANAGER)
        .first()
    )
    if not outgoing.user.is_active or workflow is None:
        raise ValidationError(
            "A pending manager request is required.", code="state_conflict"
        )
    assignments = list(_assignments(outgoing))
    if not assignments or [a.id for a in assignments] != workflow.assignment_ids:
        raise ValidationError("The assignment set has changed.", code="state_conflict")
    now = timezone.now()
    TrainerAssignment.objects.filter(pk__in=workflow.assignment_ids).update(
        ended_at=now
    )
    TrainerAssignment.objects.bulk_create(
        [
            TrainerAssignment(
                trainee_id=a.trainee_id, trainer=replacement, assigned_at=now
            )
            for a in assignments
        ]
    )
    _set_active(outgoing, actor, False)
    workflow.completed_at = now
    workflow.save(update_fields=["completed_at"])
    return dict(
        previous_trainer_id=trainer_id,
        replacement_trainer_id=replacement.id,
        transferred_trainee_count=len(assignments),
        trainer_is_active=False,
        completed_at=now,
        transfers=[
            dict(
                trainee_id=a.trainee_id,
                previous_trainer_id=trainer_id,
                new_trainer_id=replacement.id,
                assigned_at=now,
            )
            for a in assignments
        ],
    )
@transaction.atomic
def trainer_reactivate(*, trainer_id, actor):
    _require_role(actor, User.Role.MANAGER)
    trainer = get_object_or_404(_locked_trainers(), pk=trainer_id)
    if trainer.user.is_active or _pending(trainer).exists():
        raise ValidationError(
            "Trainer is active or pending reassignment.", code="state_conflict"
        )
    log = _set_active(trainer, actor, True)
    return dict(
        trainer_id=trainer.id,
        is_active=True,
        reactivated_at=log.created_at,
        reactivated_by=actor.id,
    )
                                
