from apps.trainers.models import Trainer , TrainerAssignment
from apps.trainees.models import Trainee
from apps.subscriptions.models import Subscription

from django.db.models import Prefetch , Q

def get_trainer_by_id(trainer_id):
    return Trainer.objects.select_related("user").filter(
        id=trainer_id
    ).first()

def get_trainees(
        user,
        is_active=None,
        subscription_status=None,
        trainer_id=None,
        search=None,
):
    trainees = Trainee.objects.select_related("user")

    if user.role == "TRAINER":
        trainees= trainees.filter(
            trainer_assignments__trainer__user=user,
            trainer_assignments__ended_at__isnull=True,
        )
    if is_active is not None:
        trainees=trainees.filter(user__is_active=is_active,)

    if subscription_status:
        trainees=trainees.filter(
            subscriptions__status=subscription_status,
        )

    if trainer_id is not None:
        trainees=trainees.filter(
            trainer_assignments__trainer_id=trainer_id,
            trainer_assignments__ended_at__isnull=True,
        )
    if search and search.strip():
        search=search.strip()

        trainees = trainees.filter(
            Q(user__full_name__icontains=search)
            | Q(user__email__icontains=search)
            | Q(user__phone__icontains=search)
        )

    trainees=trainees.distinct()

    return trainees.prefetch_related(
        Prefetch(
            "trainer_assignments",
            queryset=TrainerAssignment.objects.filter(
                ended_at__isnull=True
            ).select_related("trainer__user"),
            to_attr="current_assignments",
        ),
        Prefetch(
            "subscriptions",
            queryset=Subscription.objects.filter(
                status=Subscription.Status.ACTIVE
            ),
            to_attr="active_subscriptions",
        ),
    )

def get_trainee_by_id(trainee_id, user):
    trainees = Trainee.objects.select_related("user")

    if user.role == "TRAINER":
        trainees = trainees.filter(
            trainer_assignments__trainer__user=user,
            trainer_assignments__ended_at__isnull=True,
        )


    elif user.role == "TRAINEE":
        trainees = trainees.filter(user=user)

    return trainees.filter(
        id=trainee_id
    ).prefetch_related(
        Prefetch(
            "trainer_assignments",
            queryset=TrainerAssignment.objects.filter(
                ended_at__isnull=True
            ).select_related("trainer__user"),
            to_attr="current_assignments",
        ),
        Prefetch(
            "subscriptions",
            queryset=Subscription.objects.filter(
                status=Subscription.Status.ACTIVE
            ),
            to_attr="active_subscriptions",
        ),
    ).first()
def get_trainee_for_update(trainee_id):
    return Trainee.objects.select_for_update().select_related(
        "user"
    ).filter(
        id=trainee_id
    ).first()

def get_own_trainee_profile(user):
    return Trainee.objects.select_related(
        "user"
    ).filter(
        user=user
    ).prefetch_related(
        Prefetch(
            "trainer_assignments",
            queryset=TrainerAssignment.objects.filter(
                ended_at__isnull=True
            ).select_related("trainer__user"),
            to_attr="current_assignments",
        ),
        Prefetch(
            "subscriptions",
            queryset=Subscription.objects.filter(
                status=Subscription.Status.ACTIVE
            ),
            to_attr="active_subscriptions",
        ),
    ).first()