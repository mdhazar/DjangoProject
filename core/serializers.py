from typing import Any, Dict, Optional

from rest_framework import serializers

from .models import (
    User,
    Subject,
    StudentProfile,
    TutorProfile,
    LessonRequest,
)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "date_joined",
            "last_login",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "date_joined",
            "last_login",
            "created_at",
            "updated_at",
        )


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ("id", "name")
        read_only_fields = ("id",)


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "password",
        )

    def validate_role(self, value: str) -> str:
        if value not in {"student", "tutor"}:
            raise serializers.ValidationError(
                "Role must be 'student' or 'tutor'."
            )
        return value

    def create(self, validated_data: Dict[str, Any]) -> User:
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        # Auto-create related profile for convenience
        if user.role == "student":
            StudentProfile.objects.get_or_create(user=user)
        elif user.role == "tutor":
            TutorProfile.objects.get_or_create(user=user)
        return user


class StudentProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(
        source="user", queryset=User.objects.all(), write_only=True
    )

    class Meta:
        model = StudentProfile
        fields = ("user", "user_id", "grade_level")

    def validate(self, attrs: Dict[str, Any]) -> Dict[str, Any]:
        user: Optional[User] = attrs.get("user")
        if user is None and self.instance is not None:
            user = self.instance.user
        if user is not None and user.role != "student":
            raise serializers.ValidationError({
                "user_id": (
                    "Selected user must have role 'student'."
                )
            })
        return attrs


class TutorProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(
        source="user", queryset=User.objects.all(), write_only=True
    )
    subjects = SubjectSerializer(many=True, read_only=True)
    subject_ids = serializers.PrimaryKeyRelatedField(
        source="subjects",
        many=True,
        queryset=Subject.objects.all(),
        write_only=True,
    )

    class Meta:
        model = TutorProfile
        fields = (
            "user",
            "user_id",
            "bio",
            "hourly_rate",
            "rating",
            "subjects",
            "subject_ids",
        )

    def validate(self, attrs: Dict[str, Any]) -> Dict[str, Any]:
        user: Optional[User] = attrs.get("user")
        if user is None and self.instance is not None:
            user = self.instance.user
        if user is not None and user.role != "tutor":
            raise serializers.ValidationError(
                {"user_id": "Selected user must have role 'tutor'."}
            )
        return attrs


class LessonRequestSerializer(serializers.ModelSerializer):
    student = UserSerializer(read_only=True)
    student_id = serializers.PrimaryKeyRelatedField(
        source="student",
        queryset=User.objects.all(),
        write_only=True,
        required=False,
    )
    tutor = UserSerializer(read_only=True)
    tutor_id = serializers.PrimaryKeyRelatedField(
        source="tutor",
        queryset=User.objects.all(),
        allow_null=True,
        required=False,
        write_only=True,
    )
    subject = SubjectSerializer(read_only=True)
    subject_id = serializers.PrimaryKeyRelatedField(
        source="subject", queryset=Subject.objects.all(), write_only=True
    )

    class Meta:
        model = LessonRequest
        fields = (
            "id",
            "student",
            "student_id",
            "tutor",
            "tutor_id",
            "subject",
            "subject_id",
            "start_time",
            "duration_minutes",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate(self, attrs: Dict[str, Any]) -> Dict[str, Any]:
        student: Optional[User] = attrs.get("student")
        tutor: Optional[User] = attrs.get("tutor")

        if self.instance is not None:
            if student is None:
                student = self.instance.student
            if tutor is None:
                tutor = self.instance.tutor

        if student is not None and student.role != "student":
            raise serializers.ValidationError({
                "student_id": (
                    "Selected user must have role 'student'."
                )
            })
        if tutor is not None and tutor.role != "tutor":
            raise serializers.ValidationError(
                {"tutor_id": "Selected user must have role 'tutor'."}
            )
        return attrs
