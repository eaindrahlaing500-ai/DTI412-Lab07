# internships/views.py
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import SearchFilter
from rest_framework.response import Response

from .models import InternshipRequest, StudentProfile
from .permissions import IsAdvisorOrAdmin, IsStudentOrReadOnly
from .serializers import InternshipRequestSerializer, StudentProfileSerializer


class StudentProfileViewSet(viewsets.ModelViewSet):
    queryset = StudentProfile.objects.select_related('user').order_by('id')
    serializer_class = StudentProfileSerializer
    permission_classes = [IsStudentOrReadOnly]

    def perform_create(self, serializer):
        # The profile always belongs to the logged-in user.
        if StudentProfile.objects.filter(user=self.request.user).exists():
            raise ValidationError("You already have a student profile.")
        serializer.save(user=self.request.user)


class InternshipRequestViewSet(viewsets.ModelViewSet):
    queryset = InternshipRequest.objects.select_related('student__user').order_by('id')
    serializer_class = InternshipRequestSerializer
    permission_classes = [IsStudentOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ['status']
    search_fields = ['company_name']

    def _check_owner(self, serializer):
        # The object permission cannot see which student ID was sent in the payload.
        student = serializer.validated_data.get('student')
        if isinstance(student, StudentProfile) and student.user_id != self.request.user.id:
            raise PermissionDenied("You can only submit requests for your own profile.")

    def perform_create(self, serializer):
        self._check_owner(serializer)
        serializer.save()

    def perform_update(self, serializer):
        self._check_owner(serializer)
        serializer.save()

    def _set_status(self, new_status):
        internship_req = self.get_object()
        internship_req.status = new_status
        internship_req.save()
        return Response({
            "message": f"Internship request successfully {new_status.lower()}.",
            "data": self.get_serializer(internship_req).data,
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='approve',
            permission_classes=[IsAdvisorOrAdmin])
    def approve_request(self, request, pk=None):
        return self._set_status('APPROVED')

    @action(detail=True, methods=['post'], url_path='reject',
            permission_classes=[IsAdvisorOrAdmin])
    def reject_request(self, request, pk=None):
        return self._set_status('REJECTED')
