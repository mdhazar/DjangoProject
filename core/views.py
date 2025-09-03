from rest_framework import viewsets, permissions, filters, generics
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes
from django.db.models import Q

from .models import Subject, StudentProfile, TutorProfile, LessonRequest
from .serializers import (
    UserSerializer,
    SubjectSerializer,
    RegisterSerializer,
    StudentProfileSerializer,
    TutorProfileSerializer,
    LessonRequestSerializer,
)


@extend_schema(tags=["Subjects"])
class SubjectListView(generics.ListAPIView):
    queryset = Subject.objects.all().order_by("name")
    serializer_class = SubjectSerializer
    permission_classes = [permissions.IsAuthenticated]


@extend_schema(tags=["Tutors"])
class TutorProfileViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = (
        TutorProfile.objects.select_related("user")
        .prefetch_related("subjects")
        .all()
    )
    serializer_class = TutorProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [
        filters.SearchFilter,
        DjangoFilterBackend,
        filters.OrderingFilter,
    ]
    search_fields = ["user__username", "user__email", "bio"]
    filterset_fields = ["rating", "subjects"]
    ordering_fields = ["rating", "hourly_rate", "user__date_joined"]
    ordering = ["-rating"]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="subject",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                description="Filter tutors by subject id",
            ),
            OpenApiParameter(
                name="ordering",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description="Ordering fields: -rating, rating, hourly_rate",
            ),
            OpenApiParameter(
                name="search",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description="Search in username, email, bio",
            ),
        ]
    )
    def get_queryset(self):
        queryset = super().get_queryset()
        # support subject alias param
        subject_param = self.request.query_params.get("subject")
        if subject_param:
            queryset = queryset.filter(subjects=subject_param)
        return queryset


@extend_schema(tags=["Lesson Requests"])
class LessonRequestViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "patch"]
    queryset = (
        LessonRequest.objects.select_related(
            "student", "tutor", "subject"
        ).all()
    )
    serializer_class = LessonRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = [
        "student__username",
        "tutor__username",
        "subject__name",
    ]
    filterset_fields = ["status", "subject", "start_time"]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="role",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description="Scope to current user's role: student or tutor",
            ),
            OpenApiParameter(
                name="scope",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description=(
                    "Use scope=open to list unassigned pending requests "
                    "(tutors only)"
                ),
            ),
            OpenApiParameter(
                name="status",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description="Filter by status: pending, accepted, rejected",
            ),
        ]
    )
    def get_queryset(self):
        qs = super().get_queryset()
        role = self.request.query_params.get("role")
        scope = self.request.query_params.get("scope")
        user = self.request.user
        # Allow tutors to claim unassigned pending requests via
        # PATCH status=accepted
        if (
            getattr(self, "action", None) in {"update", "partial_update"}
            and user.role == "tutor"
        ):
            desired_status = self.request.data.get("status")
            if desired_status == "accepted":
                return qs.filter(
                    Q(tutor=user)
                    | Q(
                        tutor__isnull=True,
                        status="pending",
                    )
                )
        if scope == "open":
            # pending and not yet assigned to any tutor
            return qs.filter(tutor__isnull=True, status="pending")
        if role == "student":
            return qs.filter(student=user)
        if role == "tutor":
            return qs.filter(tutor=user)
        # default: only own records depending on role
        if user.role == "student":
            return qs.filter(student=user)
        if user.role == "tutor":
            return qs.filter(tutor=user)
        return qs.none()

    def perform_create(self, serializer):
        user = self.request.user
        if user.role != "student":
            raise PermissionDenied("Only students can create lesson requests.")
        # force student to current user, ignore provided student_id
        serializer.save(student=user)

    def perform_update(self, serializer):
        user = self.request.user
        instance = self.get_object()
        status_value = self.request.data.get("status")
        if status_value in {"accepted"}:
            # allow tutors to claim unassigned pending requests
            if (
                user.role == "tutor"
                and instance.tutor is None
                and instance.status == "pending"
            ):
                serializer.save(tutor=user, status="accepted")
                return
        # Only assigned tutor can change status to accepted/rejected
        if status_value in {"accepted", "rejected"}:
            if user != instance.tutor:
                raise PermissionDenied(
                    "Only the assigned tutor can change status."
                )
        # Students can edit only own requests
        if user.role == "student" and instance.student != user:
            raise PermissionDenied(
                "You cannot modify others' lesson requests."
            )
        serializer.save()


class RegisterView(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer


class MeView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        data = {"user": UserSerializer(user).data}
        # Attach role-specific profile
        if user.role == "student":
            profile = StudentProfile.objects.filter(user=user).first()
            data["profile"] = (
                StudentProfileSerializer(profile).data if profile else None
            )
        elif user.role == "tutor":
            profile = TutorProfile.objects.filter(user=user).first()
            data["profile"] = (
                TutorProfileSerializer(profile).data if profile else None
            )
        return Response(data)

    def patch(self, request, *args, **kwargs):
        user = request.user
        if user.role == "student":
            profile, _ = StudentProfile.objects.get_or_create(user=user)
            serializer = StudentProfileSerializer(
                profile,
                data=request.data,
                partial=True,
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(
                {"user": UserSerializer(user).data, "profile": serializer.data}
            )
        if user.role == "tutor":
            profile, _ = TutorProfile.objects.get_or_create(user=user)
            serializer = TutorProfileSerializer(
                profile,
                data=request.data,
                partial=True,
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(
                {"user": UserSerializer(user).data, "profile": serializer.data}
            )
        raise ValidationError({"role": "Unknown role."})
