# internships/permissions.py
from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import StudentProfile


class IsStudentOrReadOnly(BasePermission):
    """Students may create and edit their own records; other logged-in users may only read."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.method in SAFE_METHODS or request.user.role == 'STUDENT'

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        profile = obj if isinstance(obj, StudentProfile) else obj.student
        return profile.user_id == request.user.id


class IsAdvisorOrAdmin(BasePermission):
    """Only advisors and admins may approve or reject requests."""

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and (user.is_staff or user.role in ('ADVISOR', 'ADMIN'))
