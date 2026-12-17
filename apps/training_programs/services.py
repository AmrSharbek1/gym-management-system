from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.accounts.models import User
from apps.trainees.models import Trainee
from apps.trainers.exceptions import StateConflict
from apps.trainers.models import Trainer, TrainerAssignment

from .models import Exercise, TrainingDay, TrainingProgram
from .selectors import active_subscriptions

@transaction.atomic
def training_program_create(*, actor, trainee_id, days):
    if actor.role != User.Role.TRAINER or not actor.is_active:
        raise PermissionDenied
    trainee = get_object_or_404(Trainee.objects.select_for_update(), pk=trainee_id)
    trainer = get_object_or_404(Trainer, user=actor)
    get_object_or_404(
        TrainerAssignment.objects.select_for_update(),
        trainee=trainee,
        trainer=trainer,
        ended_at=None,
    )
    if not active_subscriptions(trainee_id=trainee_id).select_for_update().exists():
        raise StateConflict("An active subscription is required.")
    weekdays = [day["day_of_week"] for day in days]
    if len(set(weekdays)) != len(days) or any(
        day not in TrainingDay.Weekday.values for day in weekdays
    ):    
        raise ValidationError("Provide distinct weekdays.")
    versions = trainee.training_programs.all()
    latest = (
        versions.order_by("-version_number")
        .values_list("version_number", flat=True)
        .first()
    )        
    versions.filter(is_current=True).update(is_current=False)
    program = TrainingProgram.objects.create(
        trainee=trainee,
        version_number=(latest or 0) + 1,
        start_date=timezone.localdate(),
    )    
    for day in days:
        training_day = TrainingDay.objects.create(
            training_program=program, day_of_week=day["day_of_week"]
        )
        Exercise.objects.bulk_create(
            [
                Exercise(training_day=training_day, **exercise)
                for exercise in day["exercises"]
            ]
        )    
    return TrainingProgram.objects.prefetch_related("days__exercises").get(
        pk=program.pk
    )
