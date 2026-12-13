
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import EmergencyReport, User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password]
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "password",
            "phone_number",
            "role",
        ]
        read_only_fields = ["id"]

    def validate_role(self, value):
        if value == User.Role.ADMIN:
            raise serializers.ValidationError(
                "Administrator accounts cannot be created through registration."
            )
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(
            password=password,
            **validated_data
        )


class EmergencyReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmergencyReport
        fields = [
            "id",
            "reporter",
            "incident_type",
            "description",
            "location",
            "latitude",
            "longitude",
            "severity",
            "image_url",
            "status",
            "assigned_organization",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "reporter", "created_at", "updated_at"]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")

        if request is None:
            return fields

        if request.method == "POST":
            fields["status"].read_only = True
            fields["assigned_organization"].read_only = True
        elif request.user.role == User.Role.ORGANIZATION:
            fields["assigned_organization"].queryset = User.objects.filter(
                role=User.Role.ORGANIZATION
            )
        elif request.user.role != User.Role.ADMIN:
            fields["status"].read_only = True
            fields["assigned_organization"].read_only = True

        return fields

    def validate_latitude(self, value):
        if value is not None and not -90 <= value <= 90:
            raise serializers.ValidationError("Latitude must be between -90 and 90.")
        return value

    def validate_longitude(self, value):
        if value is not None and not -180 <= value <= 180:
            raise serializers.ValidationError(
                "Longitude must be between -180 and 180."
            )
        return value

    def validate_assigned_organization(self, value):
        if value is not None and value.role != User.Role.ORGANIZATION:
            raise serializers.ValidationError(
                "Reports can only be assigned to rescue organizations."
            )
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        if (
            request is None
            or request.method != "PATCH"
            or request.user.role != User.Role.ORGANIZATION
        ):
            return attrs

        organization = request.user
        assigned_organization = attrs.get(
            "assigned_organization",
            self.instance.assigned_organization,
        )

        if assigned_organization not in (None, organization):
            raise serializers.ValidationError({
                "assigned_organization": "Organizations can only assign reports to themselves."
            })

        if (
            "assigned_organization" in attrs
            and assigned_organization is None
            and self.instance.assigned_organization is not None
        ):
            raise serializers.ValidationError({
                "assigned_organization": "An assigned report cannot be unassigned by an organization."
            })

        if attrs.get("status") == EmergencyReport.Status.PENDING:
            raise serializers.ValidationError({
                "status": "Organizations cannot return a report to pending."
            })

        if "status" in attrs and assigned_organization is None:
            attrs["assigned_organization"] = organization

        return attrs
