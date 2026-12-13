from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import EmergencyReport, User


class EmergencyReportApiTests(APITestCase):
    def setUp(self):
        self.reporter = User.objects.create_user(
            username="reporter",
            password="test-password-123",
        )
        self.other_reporter = User.objects.create_user(
            username="other-reporter",
            password="test-password-123",
        )
        self.organization = User.objects.create_user(
            username="rescue-org",
            password="test-password-123",
            role=User.Role.ORGANIZATION,
        )
        self.other_organization = User.objects.create_user(
            username="other-org",
            password="test-password-123",
            role=User.Role.ORGANIZATION,
        )
        self.admin = User.objects.create_user(
            username="admin",
            password="test-password-123",
            role=User.Role.ADMIN,
        )

    def create_report(self, **overrides):
        values = {
            "reporter": self.reporter,
            "incident_type": EmergencyReport.IncidentType.OTHER,
            "description": "Community assistance request",
            "location": "Quezon City",
        }
        values.update(overrides)
        return EmergencyReport.objects.create(**values)

    def test_report_endpoints_require_authentication(self):
        response = self.client.get(reverse("report-list"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_can_create_report_but_cannot_set_workflow_fields(self):
        self.client.force_authenticate(user=self.reporter)

        response = self.client.post(
            reverse("report-list"),
            {
                "incident_type": EmergencyReport.IncidentType.FLOOD,
                "description": "Community assistance request",
                "location": "Quezon City",
                "status": EmergencyReport.Status.RESOLVED,
                "assigned_organization": self.organization.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        report = EmergencyReport.objects.get(pk=response.data["id"])
        self.assertEqual(report.reporter, self.reporter)
        self.assertEqual(report.status, EmergencyReport.Status.PENDING)
        self.assertIsNone(report.assigned_organization)
        self.assertEqual(response.data["incident_type"], "FLOOD")

    def test_users_only_list_and_view_their_own_reports(self):
        own_report = self.create_report()
        other_report = self.create_report(reporter=self.other_reporter)
        self.client.force_authenticate(user=self.reporter)

        response = self.client.get(reverse("report-list"))
        detail_response = self.client.get(
            reverse("report-detail", args=[own_report.pk])
        )
        hidden_response = self.client.get(
            reverse("report-detail", args=[other_report.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data], [own_report.pk])
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(hidden_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_organization_sees_unassigned_pending_and_its_own_reports(self):
        available = self.create_report()
        assigned_to_self = self.create_report(
            status=EmergencyReport.Status.RESPONDING,
            assigned_organization=self.organization,
        )
        self.create_report(
            status=EmergencyReport.Status.RESPONDING,
            assigned_organization=self.other_organization,
        )
        self.create_report(
            status=EmergencyReport.Status.RESOLVED,
        )
        self.client.force_authenticate(user=self.organization)

        response = self.client.get(reverse("report-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            {item["id"] for item in response.data},
            {available.pk, assigned_to_self.pk},
        )

    def test_organization_can_claim_and_update_an_available_report(self):
        report = self.create_report()
        self.client.force_authenticate(user=self.organization)

        response = self.client.patch(
            reverse("report-detail", args=[report.pk]),
            {"status": EmergencyReport.Status.ASSIGNED},
            format="json",
        )

        report.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(report.status, EmergencyReport.Status.ASSIGNED)
        self.assertEqual(report.assigned_organization, self.organization)
        self.assertEqual(response.data["assigned_organization"], self.organization.pk)

    def test_organization_cannot_update_another_organizations_report(self):
        report = self.create_report(
            status=EmergencyReport.Status.RESPONDING,
            assigned_organization=self.other_organization,
        )
        self.client.force_authenticate(user=self.organization)

        response = self.client.patch(
            reverse("report-detail", args=[report.pk]),
            {"status": EmergencyReport.Status.RESOLVED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_organization_cannot_assign_to_another_organization(self):
        report = self.create_report()
        self.client.force_authenticate(user=self.organization)

        response = self.client.patch(
            reverse("report-detail", args=[report.pk]),
            {"assigned_organization": self.other_organization.pk},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        report.refresh_from_db()
        self.assertIsNone(report.assigned_organization)

    def test_regular_user_cannot_update_report_status(self):
        report = self.create_report()
        self.client.force_authenticate(user=self.reporter)

        response = self.client.patch(
            reverse("report-detail", args=[report.pk]),
            {"status": EmergencyReport.Status.RESOLVED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        report.refresh_from_db()
        self.assertEqual(report.status, EmergencyReport.Status.PENDING)

    def test_admin_can_assign_and_update_a_report(self):
        report = self.create_report()
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            reverse("report-detail", args=[report.pk]),
            {
                "status": EmergencyReport.Status.RESPONDING,
                "assigned_organization": self.organization.pk,
            },
            format="json",
        )

        report.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(report.status, EmergencyReport.Status.RESPONDING)
        self.assertEqual(report.assigned_organization, self.organization)

    def test_report_rejects_out_of_range_coordinates(self):
        self.client.force_authenticate(user=self.reporter)

        response = self.client.post(
            reverse("report-list"),
            {
                "incident_type": EmergencyReport.IncidentType.FLOOD,
                "description": "Community assistance request",
                "location": "Quezon City",
                "latitude": 95,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("latitude", response.data)
