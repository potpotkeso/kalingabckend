
from django.contrib.auth import authenticate
from django.db.models import Q
from rest_framework import generics, status
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import EmergencyReport, User
from .serializers import EmergencyReportSerializer, RegisterSerializer


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)

        if serializer.is_valid():
            user = serializer.save()
            token, created = Token.objects.get_or_create(user=user)

            return Response({
                "message": "Account created successfully.",
                "token": token.key,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "phone_number": user.phone_number,
                    "role": user.role,
                }
            }, status=status.HTTP_201_CREATED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        username = request.data.get("username")
        password = request.data.get("password")

        if not password or not (email or username):
            return Response({
                "error": "Email or username and password are required."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Support login using email or username.
        if email:
            matching_users = User.objects.filter(
                email__iexact=email.strip()
            )

            if matching_users.count() != 1:
                return Response({
                    "error": "Invalid email or password."
                }, status=status.HTTP_401_UNAUTHORIZED)

            username = matching_users.first().username

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is None:
            return Response({
                "error": "Invalid email/username or password."
            }, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            return Response({
                "error": "This account is inactive."
            }, status=status.HTTP_403_FORBIDDEN)

        token, created = Token.objects.get_or_create(user=user)

        return Response({
            "message": "Login successful.",
            "token": token.key,
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "phone_number": user.phone_number,
                "role": user.role,
            }
        }, status=status.HTTP_200_OK)


class ProfileView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        return Response({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "phone_number": user.phone_number,
            "role": user.role,
        })


class EmergencyReportQuerysetMixin:
    def get_queryset(self):
        user = self.request.user

        reports = EmergencyReport.objects.select_related(
            "reporter",
            "assigned_organization",
        )

        if user.role == User.Role.ADMIN:
            return reports

        if user.role == User.Role.ORGANIZATION:
            return reports.filter(
                Q(assigned_organization=user)
                | Q(
                    status=EmergencyReport.Status.PENDING,
                    assigned_organization__isnull=True,
                )
            )

        return reports.filter(reporter=user)


class EmergencyReportListCreateView(
    EmergencyReportQuerysetMixin,
    generics.ListCreateAPIView,
):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = EmergencyReportSerializer

    def create(self, request, *args, **kwargs):
        if request.user.role not in (
            User.Role.USER,
            User.Role.ADMIN,
        ):
            raise PermissionDenied(
                "Only users and administrators can create emergency reports."
            )

        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(reporter=self.request.user)


class EmergencyReportDetailView(
    EmergencyReportQuerysetMixin,
    generics.RetrieveUpdateAPIView,
):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = EmergencyReportSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def partial_update(self, request, *args, **kwargs):
        if request.user.role not in (
            User.Role.ORGANIZATION,
            User.Role.ADMIN,
        ):
            raise PermissionDenied(
                "Only response organizations and administrators can update reports."
            )

        return super().partial_update(request, *args, **kwargs)
