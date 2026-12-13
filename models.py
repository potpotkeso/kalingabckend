
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class KalingaUserManager(UserManager):

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", "ADMIN")
        return super().create_superuser(
            username,
            email=email,
            password=password,
            **extra_fields
        )


class User(AbstractUser):

    class Role(models.TextChoices):
        USER = "USER", "User"
        ORGANIZATION = "ORGANIZATION", "Rescue Organization"
        ADMIN = "ADMIN", "Administrator"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.USER
    )

    phone_number = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )

    objects = KalingaUserManager()

    def __str__(self):
        return f"{self.username} ({self.role})"


class EmergencyReport(models.Model):

    class IncidentType(models.TextChoices):
        FLOOD = "FLOOD", "Flood"
        EARTHQUAKE = "EARTHQUAKE", "Earthquake"
        FIRE = "FIRE", "Fire"
        LANDSLIDE = "LANDSLIDE", "Landslide"
        TYPHOON = "TYPHOON", "Typhoon"
        OTHER = "OTHER", "Other"

    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        ASSIGNED = "ASSIGNED", "Assigned"
        RESPONDING = "RESPONDING", "Responding"
        RESOLVED = "RESOLVED", "Resolved"
        REJECTED = "REJECTED", "Rejected"

    reporter = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="emergency_reports"
    )

    incident_type = models.CharField(
        max_length=20,
        choices=IncidentType.choices
    )

    description = models.TextField()
    location = models.CharField(max_length=255)

    latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.MEDIUM
    )

    image_url = models.URLField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    assigned_organization = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_emergency_reports"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Emergency #{self.id} - {self.incident_type}"
