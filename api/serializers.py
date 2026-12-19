from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import serializers

from accounts.models import StudentProfile
from accounts.roles import STUDENT, is_administrator
from accounts.validators import validate_phone
from notifications.models import Notification
from projects.models import Project
from tasks.models import Submission, Task

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("That username is already taken.")
        return value

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate_phone(self, value):
        validate_phone(value)
        return value

    def validate_password(self, value):
        from django.contrib.auth.password_validation import validate_password

        validate_password(value)
        return value

    def create(self, validated_data):
        phone = validated_data.pop("phone", "")
        user = User.objects.create_user(**validated_data)
        group, _ = Group.objects.get_or_create(name=STUDENT)
        user.groups.add(group)
        profile = user.profile
        profile.phone = phone
        profile.save(update_fields=["phone", "updated_at"])
        return user


class MeSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(source="profile.phone", required=False, allow_blank=True)
    college = serializers.CharField(source="profile.college", required=False, allow_blank=True)
    course = serializers.CharField(source="profile.course", required=False, allow_blank=True)
    bio = serializers.CharField(source="profile.bio", required=False, allow_blank=True)
    notify_by_email = serializers.BooleanField(source="profile.notify_by_email", required=False)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone",
            "college",
            "course",
            "bio",
            "notify_by_email",
        ]
        read_only_fields = ["id", "username"]

    def validate_email(self, value):
        email = value.strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", {})
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        profile, _ = StudentProfile.objects.get_or_create(user=instance)
        for attr, value in profile_data.items():
            setattr(profile, attr, value)
        profile.save()
        return instance


class ProjectSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source="owner.username", read_only=True)
    progress = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            "id",
            "owner",
            "owner_username",
            "title",
            "description",
            "status",
            "hold_reason",
            "start_date",
            "due_date",
            "progress",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "owner", "created_at", "updated_at"]

    def get_progress(self, obj):
        return obj.progress_percent

    def validate(self, attrs):
        instance = self.instance
        start = attrs.get("start_date", getattr(instance, "start_date", None))
        due = attrs.get("due_date", getattr(instance, "due_date", None))
        status = attrs.get("status", getattr(instance, "status", Project.Status.PLANNING))
        hold = attrs.get("hold_reason", getattr(instance, "hold_reason", ""))
        if start and due and due < start:
            raise serializers.ValidationError({"due_date": "Due date cannot be before the start date."})
        if status == Project.Status.ON_HOLD and not hold:
            raise serializers.ValidationError({"hold_reason": "Provide a reason when the project is on hold."})
        return attrs


class TaskSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(source="project.title", read_only=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "project",
            "project_title",
            "title",
            "description",
            "status",
            "priority",
            "priority_justification",
            "due_date",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        request = self.context["request"]
        instance = self.instance
        project = attrs.get("project", getattr(instance, "project", None))
        if project and not is_administrator(request.user) and project.owner_id != request.user.id:
            raise serializers.ValidationError({"project": "You can only use your own projects."})
        priority = attrs.get("priority", getattr(instance, "priority", Task.Priority.MEDIUM))
        justification = attrs.get(
            "priority_justification",
            getattr(instance, "priority_justification", ""),
        )
        if priority == Task.Priority.HIGH and not justification:
            raise serializers.ValidationError(
                {"priority_justification": "High priority tasks need a short justification."}
            )
        due = attrs.get("due_date", getattr(instance, "due_date", None))
        if project and due and project.due_date and due > project.due_date:
            raise serializers.ValidationError(
                {"due_date": "Task due date cannot be after the project due date."}
            )
        return attrs


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "body", "code", "is_read", "created_at"]
        read_only_fields = ["id", "title", "body", "code", "is_read", "created_at"]


class SubmissionSerializer(serializers.ModelSerializer):
    task_title = serializers.CharField(source="task.title", read_only=True)
    submitted_by_username = serializers.CharField(source="submitted_by.username", read_only=True)

    class Meta:
        model = Submission
        fields = [
            "id",
            "task",
            "task_title",
            "submitted_by",
            "submitted_by_username",
            "notes",
            "link",
            "attachment",
            "created_at",
        ]
        read_only_fields = ["id", "submitted_by", "created_at"]

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:
            fields["task"].read_only = True
        return fields

    def validate_task(self, task):
        request = self.context["request"]
        if not is_administrator(request.user) and task.project.owner_id != request.user.id:
            raise serializers.ValidationError("You can only submit work for your own tasks.")
        return task

    def validate_notes(self, value):
        value = value.strip()
        if len(value) < 10:
            raise serializers.ValidationError("Describe your work in at least 10 characters.")
        return value
