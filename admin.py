
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User
from .models import EmergencyReport


@admin.register(User)
class KalingaUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (
        ("Kalinga Information", {
            "fields": ("role", "phone_number"),
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Kalinga Information", {
            "fields": ("role", "phone_number"),
        }),
    )

    list_display = (
        "username",
        "email",
        "role",
        "phone_number",
        "is_active",
        "is_staff",
    )

    list_filter = ("role", "is_active", "is_staff")
    
@admin.register(EmergencyReport)
class EmergencyReportAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "incident_type",
        "reporter",
        "location",
        "severity",
        "status",
        "assigned_organization",
        "created_at",
    )

    list_filter = (
        "incident_type",
        "severity",
        "status",
        "created_at",
    )

    search_fields = (
        "description",
        "incident_type",
        "location",
        "reporter__username",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

