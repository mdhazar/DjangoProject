from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Subject, StudentProfile, TutorProfile, LessonRequest


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        'username', 'email', 'role', 'first_name', 'last_name',
        'is_active', 'date_joined'
    )
    list_filter = ('role', 'is_active', 'is_staff', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_joined',)

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Role Information', {'fields': ('role',)}),
    )

    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Role Information', {'fields': ('role',)}),
    )


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)
    ordering = ('name',)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'grade_level')
    list_filter = ('grade_level',)
    search_fields = ('user__username', 'user__email', 'grade_level')
    raw_id_fields = ('user',)


@admin.register(TutorProfile)
class TutorProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'hourly_rate', 'rating')
    list_filter = ('rating',)
    search_fields = ('user__username', 'user__email', 'bio')
    filter_horizontal = ('subjects',)
    raw_id_fields = ('user',)


@admin.register(LessonRequest)
class LessonRequestAdmin(admin.ModelAdmin):
    list_display = (
        'student', 'tutor', 'subject', 'start_time', 'status', 'created_at'
    )
    list_filter = ('status', 'subject', 'start_time', 'created_at')
    search_fields = (
        'student__username', 'tutor__username', 'subject__name'
    )
    raw_id_fields = (
        'student', 'tutor'
    )
    date_hierarchy = 'start_time'
    ordering = ('-created_at',)
