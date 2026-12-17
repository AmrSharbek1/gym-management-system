from django.db.models import Count, Q
from django.shortcuts import get_object_or_404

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
    return get_object_or_404(trainer_list(), pk=trainer_id)


def trainer_summary(*, user):
    return get_object_or_404(trainer_list(), user=user)
