import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def map_report_statuses(apps, schema_editor):
    report_model = apps.get_model("api", "EmergencyReport")
    report_model.objects.filter(status="ACCEPTED").update(status="ASSIGNED")
    report_model.objects.filter(status="IN_PROGRESS").update(status="RESPONDING")


def restore_report_statuses(apps, schema_editor):
    report_model = apps.get_model("api", "EmergencyReport")
    report_model.objects.filter(status="ASSIGNED").update(status="ACCEPTED")
    report_model.objects.filter(status="RESPONDING").update(status="IN_PROGRESS")


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0003_generalize_report"),
    ]

    operations = [
        migrations.RenameModel(
            old_name="Report",
            new_name="EmergencyReport",
        ),
        migrations.AddField(
            model_name="emergencyreport",
            name="incident_type",
            field=models.CharField(
                choices=[
                    ("FLOOD", "Flood"),
                    ("EARTHQUAKE", "Earthquake"),
                    ("FIRE", "Fire"),
                    ("LANDSLIDE", "Landslide"),
                    ("TYPHOON", "Typhoon"),
                    ("OTHER", "Other"),
                ],
                default="OTHER",
                max_length=20,
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="emergencyreport",
            name="severity",
            field=models.CharField(
                choices=[
                    ("LOW", "Low"),
                    ("MEDIUM", "Medium"),
                    ("HIGH", "High"),
                    ("CRITICAL", "Critical"),
                ],
                default="MEDIUM",
                max_length=20,
            ),
        ),
        migrations.RunPython(
            map_report_statuses,
            restore_report_statuses,
        ),
        migrations.AlterField(
            model_name="emergencyreport",
            name="status",
            field=models.CharField(
                choices=[
                    ("PENDING", "Pending"),
                    ("VERIFIED", "Verified"),
                    ("ASSIGNED", "Assigned"),
                    ("RESPONDING", "Responding"),
                    ("RESOLVED", "Resolved"),
                    ("REJECTED", "Rejected"),
                ],
                default="PENDING",
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="emergencyreport",
            name="assigned_organization",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="assigned_emergency_reports",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AlterField(
            model_name="emergencyreport",
            name="reporter",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="emergency_reports",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
