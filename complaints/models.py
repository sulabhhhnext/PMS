from django.db import IntegrityError, models, transaction
from django.urls import reverse
from django.utils import timezone

from core.utils import next_code
from prisoners.models import Prisoner


class Complaint(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
        RESOLVED = 'RESOLVED', 'Resolved'
        REJECTED = 'REJECTED', 'Rejected'

    class Type(models.TextChoices):
        FOOD = 'Food', 'Food and nutrition'
        HEALTH = 'Health', 'Health care'
        FACILITIES = 'Facilities', 'Facilities and cleanliness'
        STAFF = 'Staff conduct', 'Staff conduct'
        SAFETY = 'Safety', 'Safety and security'
        VISITATION = 'Visitation', 'Visitation'
        LEGAL = 'Legal', 'Legal access'
        OTHER = 'Other', 'Other'

    complaint_id = models.CharField('Complaint ID', max_length=20, unique=True, editable=False)
    prisoner = models.ForeignKey(Prisoner, on_delete=models.CASCADE, related_name='complaints')
    complaint_type = models.CharField(max_length=20, choices=Type.choices)
    description = models.TextField()
    date_submitted = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    admin_response = models.TextField('Administrator response', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_submitted', '-id']

    def __str__(self):
        return f'{self.complaint_id} ({self.prisoner.full_name})'

    def get_absolute_url(self):
        return reverse('complaints:detail', args=[self.pk])

    def save(self, *args, **kwargs):
        if self.complaint_id:
            return super().save(*args, **kwargs)
        for _ in range(5):                       # same retry idea as Prisoner IDs
            self.complaint_id = next_code(Complaint, 'complaint_id', 'C')
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError:
                self.complaint_id = ''
        raise IntegrityError('Could not generate a unique complaint ID. Please try again.')

    @property
    def badge_class(self):
        return {
            self.Status.PENDING: 'soft-amber',
            self.Status.UNDER_REVIEW: 'soft-blue',
            self.Status.RESOLVED: 'soft-green',
            self.Status.REJECTED: 'soft-red',
        }[self.status]
