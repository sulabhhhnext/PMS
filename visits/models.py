from django.db import models

from prisoners.models import Prisoner, phone_validator


class VisitRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        COMPLETED = 'COMPLETED', 'Completed'

    class Relationship(models.TextChoices):
        SPOUSE = 'Spouse', 'Spouse'
        PARENT = 'Parent', 'Parent'
        CHILD = 'Child', 'Child'
        SIBLING = 'Sibling', 'Sibling'
        RELATIVE = 'Relative', 'Other relative'
        FRIEND = 'Friend', 'Friend'
        LAWYER = 'Lawyer', 'Lawyer'
        OTHER = 'Other', 'Other'

    # The prisoner is stored ONCE in the Prisoner table; here we only point to it.
    prisoner = models.ForeignKey(Prisoner, on_delete=models.CASCADE, related_name='visit_requests')
    visitor_name = models.CharField(max_length=100)
    visitor_phone = models.CharField(max_length=20, validators=[phone_validator])
    relationship = models.CharField('Relationship with prisoner', max_length=20, choices=Relationship.choices)
    requested_date = models.DateField()
    requested_time = models.TimeField()
    purpose = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    admin_notes = models.TextField('Administrator notes', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.visitor_name} -> {self.prisoner.full_name} on {self.requested_date}'

    @property
    def badge_class(self):
        return {
            self.Status.PENDING: 'soft-amber',
            self.Status.APPROVED: 'soft-green',
            self.Status.REJECTED: 'soft-red',
            self.Status.COMPLETED: 'soft-blue',
        }[self.status]
