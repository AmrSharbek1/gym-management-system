from rest_framework import serializers

from apps.trainers.serializers import PaginationSerializer

from .models import TrainingDay


class TrainingProgramFilterSerializer(PaginationSerializer):
    is_current = serializers.BooleanField(required=False, allow_null=True, default=None)
class ExerciseSerializer(serializers.Serializer):
    exercise_name = serializers.CharField(max_length=255)
    sets = serializers.IntegerField(min_value=-(2**31), max_value=2**31 - 1)
    repetitions = serializers.IntegerField(min_value=-(2**31), max_value=2**31 - 1)
class TrainingDaySerializer(serializers.Serializer):
    day_of_week = serializers.ChoiceField(choices=TrainingDay.Weekday.choices)
    exercises = ExerciseSerializer(many=True)

class TrainingProgramInputSerializer(serializers.Serializer):
    days = TrainingDaySerializer(many=True)

    def validate_days(self, days):
        weekdays = {day["day_of_week"] for day in days}
        if len(weekdays) != len(days):
            raise serializers.ValidationError("Each weekday must be unique.")
        return days

class ExerciseOutputSerializer(ExerciseSerializer):
    id = serializers.IntegerField()

class TrainingDayOutputSerializer(TrainingDaySerializer):
    id = serializers.IntegerField()
    exercises = ExerciseOutputSerializer(many=True)

class TrainingProgramSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    version_number = serializers.IntegerField()
    start_date = serializers.DateField()
    is_current = serializers.BooleanField()


class TrainingProgramOutputSerializer(TrainingProgramSerializer):
    created_at = serializers.DateTimeField()
    days = TrainingDayOutputSerializer(many=True)

class TrainingProgramCreatedSerializer(TrainingProgramOutputSerializer):
    trainee_id = serializers.IntegerField()

class CurrentTrainingProgramSerializer(TrainingProgramSerializer):
    trainee_id = serializers.IntegerField()
    is_usable = serializers.BooleanField()
    usability_reason = serializers.CharField(allow_null=True)
    days = TrainingDaySerializer(many=True)
