from django.db import models
from django.db.models import Q


class TrainingProgram(models.Model):
    trainee = models.ForeignKey(
        "trainees.Trainee",
        on_delete=models.PROTECT,
        related_name="training_programs",
    )
    version_number = models.PositiveIntegerField()
    start_date = models.DateField()
    is_current = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["trainee", "version_number"],
                name="unique_training_program_version_per_trainee",
            ),
            models.UniqueConstraint(
                fields=["trainee"],
                condition=Q(is_current=True),
                name="one_current_training_program_per_trainee",
            ),
        ]

    def __str__(self):
        return f"Trainee {self.trainee_id} - v{self.version_number}"


class TrainingDay(models.Model):
    class Weekday(models.TextChoices):
        SATURDAY = "SATURDAY", "Saturday"
        SUNDAY = "SUNDAY", "Sunday"
        MONDAY = "MONDAY", "Monday"
        TUESDAY = "TUESDAY", "Tuesday"
        WEDNESDAY = "WEDNESDAY", "Wednesday"
        THURSDAY = "THURSDAY", "Thursday"
        FRIDAY = "FRIDAY", "Friday"

    training_program = models.ForeignKey(
        TrainingProgram,
        on_delete=models.PROTECT,
        related_name="days",
    )
    day_of_week = models.CharField(max_length=15, choices=Weekday.choices)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["training_program", "day_of_week"],
                name="unique_weekday_per_training_program",
            ),
        ]

    def __str__(self):
        return f"{self.training_program} - {self.day_of_week}"


class Exercise(models.Model):
    training_day = models.ForeignKey(
        TrainingDay,
        on_delete=models.PROTECT,
        related_name="exercises",
    )
    exercise_name = models.CharField(max_length=255)
    sets = models.IntegerField()
    repetitions = models.IntegerField()

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.exercise_name
