# internships/serializers.py
from django.db import transaction
from rest_framework import serializers

from .models import InternshipRequest, StudentProfile


class StudentProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.get_full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = StudentProfile
        fields = ['id', 'student_id', 'full_name', 'email', 'gpa', 'major']

    def validate_gpa(self, value):
        if value < 2:
            raise serializers.ValidationError(
                "GPA must be at least 2.00 to apply for an internship.")
        return value


class NestedStudentProfileSerializer(StudentProfileSerializer):
    """Profile inside a request payload. Uniqueness of student_id is checked by the
    parent serializer, which knows whether the profile is being created or updated."""

    class Meta(StudentProfileSerializer.Meta):
        extra_kwargs = {'student_id': {'validators': []}}


class InternshipRequestSerializer(serializers.ModelSerializer):
    """Accepts either `student` (profile ID) or a nested `student_detail` object."""

    student_detail = NestedStudentProfileSerializer(source='student', required=False)

    class Meta:
        model = InternshipRequest
        fields = [
            'id', 'student', 'student_detail', 'company_name',
            'position', 'start_date', 'end_date', 'status', 'created_at',
        ]
        read_only_fields = ['status', 'created_at']
        extra_kwargs = {'student': {'required': False}}

    def _target_profile(self):
        """Profile that nested data applies to: the request's own, or the user's."""
        if self.instance:
            return self.instance.student
        return StudentProfile.objects.filter(user=self.context['request'].user).first()

    def validate(self, data):
        # On PATCH, compare against the stored value of the date that was not sent.
        start_date = data.get('start_date', getattr(self.instance, 'start_date', None))
        end_date = data.get('end_date', getattr(self.instance, 'end_date', None))

        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError({
                "end_date": "End date must be strictly after the start date."
            })

        # Both fields share source='student': a dict here means nested data was sent.
        student = data.get('student')
        if student is None and self.instance is None:
            raise serializers.ValidationError({
                "student": "Provide a student ID or a student_detail object."
            })
        if isinstance(student, dict):
            self._validate_nested(student)
        return data

    def _validate_nested(self, nested):
        target = self._target_profile()
        sent_id = self.initial_data.get('student')
        if sent_id is not None and (target is None or str(sent_id) != str(target.pk)):
            raise serializers.ValidationError({
                "student": "student and student_detail refer to different profiles."
            })
        others = StudentProfile.objects.exclude(pk=target.pk if target else None)
        if 'student_id' in nested and others.filter(student_id=nested['student_id']).exists():
            raise serializers.ValidationError({
                "student_detail": {"student_id": ["This student ID is already in use."]}
            })

    def _save_profile(self, nested):
        profile = self._target_profile() or StudentProfile(user=self.context['request'].user)
        for field, value in nested.items():
            setattr(profile, field, value)
        profile.save()
        return profile

    @transaction.atomic
    def create(self, validated_data):
        if isinstance(validated_data['student'], dict):
            validated_data['student'] = self._save_profile(validated_data['student'])
        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        if isinstance(validated_data.get('student'), dict):
            validated_data['student'] = self._save_profile(validated_data['student'])
        return super().update(instance, validated_data)
