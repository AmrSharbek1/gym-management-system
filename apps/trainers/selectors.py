from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.accounts.models import User
from apps.subscriptions.models import Subscription
from apps.trainees.models import Trainee

from .models import Trainer
def profile_list(*, queryset, search=None, is_active=None):
    if is_active is not None:
        queryset = queryset.filter(user__is_active=is_active)
    if search:
        queryset = queryset.filter(
            Q(user__full_name__icontains=search)
            | Q(user__email__icontains=search)
            | Q(user__phone__icontains=search)
        )
    return queryset.select_related("user").order_by("id")
def trainer_list(*, is_active=None, search=None):
    queryset = Trainer.objects.annotate(
        assigned_trainee_count=Count(
            "trainee_assignments", filter=Q(trainee_assignments__ended_at=None)
        )
    )
    return profile_list(queryset=queryset, is_active=is_active, search=search)
def trainer_get(*, trainer_id):
    return trainer_list().filter(pk=trainer_id).first()


def trainer_summary(*, user):
    return trainer_list().filter(user=user).first()
def assigned_trainee_list(*, trainer_id, actor, search=None, account_is_active=None):
    trainers = Trainer.objects.all()
    if actor.role == User.Role.TRAINER:
        trainers = trainers.filter(user=actor)
    trainer = get_object_or_404(trainers, pk=trainer_id)
    subscriptions = Subscription.objects.order_by("-start_date", "-id")
    trainees = Trainee.objects.filter(
        trainer_assignments__trainer=trainer, trainer_assignments__ended_at=None
    ).prefetch_related(
        Prefetch(
            "subscriptions", queryset=subscriptions, to_attr="subscription_records"
        )
    )
    return profile_list(queryset=trainees, search=search, is_active=account_is_active)
def trainer_history(*, trainee_id, actor):
    trainees = Trainee.objects.all()
    if actor.role == User.Role.TRAINEE:
        trainees = trainees.filter(user=actor)
    trainee = get_object_or_404(trainees, pk=trainee_id)
    return trainee.trainer_assignments.select_related("trainer__user").order_by(
        "assigned_at", "id"
    )
def trainee_subscription(*, trainee):
    today = timezone.localdate()
    for subscription in trainee.subscription_records:
        if subscription.start_date <= today:
            return subscription
    if trainee.subscription_records:
        return trainee.subscription_records[-1]
    return None