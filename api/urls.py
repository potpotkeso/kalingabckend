
from django.urls import path
from .views import (
    LoginView,
    ProfileView,
    RegisterView,
    EmergencyReportDetailView,
    EmergencyReportListCreateView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("me/", ProfileView.as_view(), name="profile"),
    path(
        "reports/",
        EmergencyReportListCreateView.as_view(),
        name="report-list",
    ),
    path(
        "reports/<int:pk>/",
        EmergencyReportDetailView.as_view(),
        name="report-detail",
    ),
]
