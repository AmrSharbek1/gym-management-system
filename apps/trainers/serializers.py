from rest_framework import serializers


class PaginationSerializer(serializers.Serializer):
    page = serializers.IntegerField(min_value=1, required=False)
    page_size = serializers.IntegerField(min_value=1, max_value=100, required=False)


class TrainerFilterSerializer(PaginationSerializer):
    search = serializers.CharField(required=False)
    is_active = serializers.BooleanField(required=False, allow_null=True, default=None)


class TrainerUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=255, required=False)
    email = serializers.EmailField(max_length=255, required=False)
    phone = serializers.CharField(max_length=20, required=False)

    def validate(self, attrs):
        if not attrs or set(self.initial_data) - set(self.fields):
            raise serializers.ValidationError("Provide only the supported fields.")
        return attrs
class TrainerInputSerializer(TrainerUpdateSerializer):
    full_name = serializers.CharField(max_length=255)
    email = serializers.EmailField(max_length=255)
    phone = serializers.CharField(max_length=20)
    initial_password = serializers.CharField(write_only=True, trim_whitespace=False)


class TrainerOutputSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    user_id = serializers.IntegerField()
    full_name = serializers.CharField(source="user.full_name")
    email = serializers.EmailField(source="user.email")
    phone = serializers.CharField(source="user.phone")
    is_active = serializers.BooleanField(source="user.is_active")


class TrainerDetailSerializer(TrainerOutputSerializer):
    assigned_trainee_count = serializers.IntegerField()


class TrainerCreatedSerializer(TrainerOutputSerializer):
    role = serializers.CharField(source="user.role")


class TrainerSummarySerializer(serializers.Serializer):
    trainer_id = serializers.IntegerField(source="id")
    full_name = serializers.CharField(source="user.full_name")
    is_active = serializers.BooleanField(source="user.is_active")
    assigned_trainee_count = serializers.IntegerField()
        