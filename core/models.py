from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator


class User(AbstractUser):
    ROLES = [
        ('student', 'Student'),
        ('tutor', 'Tutor'),
    ]
    role = models.CharField(max_length=7, choices=ROLES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.username} ({self.role})"


class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['name']

class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    grade_level = models.CharField(max_length=50, blank=True, null=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.grade_level}"
    

class TutorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    bio = models.TextField(blank=True, null=True)
    hourly_rate = models.DecimalField(
        max_digits=4,
        decimal_places=3,
        blank=True,
        null=True,
        validators=[MinValueValidator(0.01)]
    )
    rating = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        blank=True,
        null=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)]
    )
    subjects = models.ManyToManyField(
        Subject, related_name='tutors', blank=True
    )

    def __str__(self):
        subjects = ", ".join(self.subjects.values_list("name", flat=True)[:3])
        if self.subjects.count() > 3:
            subjects += ", ..."
        return f"{self.user.username} - {subjects or 'No subjects'}"


class LessonRequest(models.Model):
    STATUS = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ]
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='lesson_requests_as_student',
        limit_choices_to={'role': 'student'}
    )
    tutor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='lesson_requests_for_tutor',
        limit_choices_to={'role': 'tutor'}
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    start_time = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(
        validators=[MinValueValidator(15), MaxValueValidator(480)]
    )
    status = models.CharField(
        max_length=8, choices=STATUS, default='pending'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        tutor_name = self.tutor.username if self.tutor else 'Unassigned'
        return (
            f"{self.student.username} -> {tutor_name} "
            f"({self.subject.name}) - {self.status}"
        )

