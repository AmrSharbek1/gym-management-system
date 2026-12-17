from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from apps.accounts.models import User
from apps.subscriptions.models import Subscription
from apps.trainees.models import Trainee
from apps.trainers.models import TrainerAssignment

from .models import TrainingProgram

def active_subscriptions(*, trainee_id):
    today = timezone.localdate()
    return Subscription.objects.filter(
        trainee_id=trainee_id,
        status=Subscription.Status.ACTIVE,
        start_date__lte=today,
        end_date__gte=today,
    )

def training_program_list(*, actor, trainee_id, is_current=None):
    programs = TrainingProgram.objects.filter(trainee_id=trainee_id).prefetch_related(
        "days__exercises"
    )
    if actor.role == User.Role.TRAINEE:
        get_object_or_404(Trainee, pk=trainee_id, user=actor)
        programs = programs.filter(trainee__user=actor)
    elif actor.role == User.Role.TRAINER:
        get_object_or_404(Trainee, pk=trainee_id)
        assignments = TrainerAssignment.objects.filter(
            trainee_id=trainee_id, trainer__user=actor
        )    

        if not assignments.exists():
            raise PermissionDenied
        if not assignments.filter(ended_at=None).exists():
            raise Http404
        programs = programs.filter(
            trainee__trainer_assignments__trainer__user=actor,
            trainee__trainer_assignments__ended_at=None,
        )        
    else:
        raise PermissionDenied
    if is_current is not None:
        programs = programs.filter(is_current=is_current)
    return programs 
def current_training_program_get(*, actor, trainee_id):
    programs = training_program_list(
        actor=actor, trainee_id=trainee_id, is_current=True
    )
    program = get_object_or_404(programs)
    program.is_usable = active_subscriptions(trainee_id=trainee_id).exists()
    program.usability_reason = None if program.is_usable else "SUBSCRIPTION_EXPIRED"
    return program       