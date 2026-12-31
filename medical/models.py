from django.db import models
from django.utils import timezone

from prisoners.models import Prisoner


class MedicalRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'

    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        EMERGENCY = 'EMERGENCY', 'Emergency'

    prisoner = models.ForeignKey(Prisoner, on_delete=models.CASCADE, related_name='medical_requests')
    request_date = models.DateField(default=timezone.localdate)
    medical_issue = models.CharField(max_length=200)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    assigned_staff = models.CharField('Doctor / medical staff', max_length=100, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-request_date', '-created_at']

    def __str__(self):
        return f'{self.prisoner.full_name}: {self.medical_issue}'

    @property
    def badge_class(self):
        return {
            self.Status.PENDING: 'soft-amber',
            self.Status.IN_PROGRESS: 'soft-blue',
            self.Status.COMPLETED: 'soft-green',
        }[self.status]

    @property
    def priority_class(self):
        return {
            self.Priority.LOW: 'soft-slate',
            self.Priority.MEDIUM: 'soft-blue',
            self.Priority.HIGH: 'soft-amber',
            self.Priority.EMERGENCY: 'soft-red',
        }[self.priority]
