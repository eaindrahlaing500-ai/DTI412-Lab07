from django.contrib import admin

from .models import InternshipRequest, StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'student_id', 'user', 'major', 'gpa')


@admin.register(InternshipRequest)
class InternshipRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'company_name', 'position', 'student', 'status', 'start_date', 'end_date')
    list_filter = ('status',)
