from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class DutySchedule(models.Model):
    class DutyType(models.TextChoices):
        GUARD = 'Guard duty', 'Guard duty'
        PATROL = 'Patrol', 'Patrol'
        GATE = 'Gate control', 'Gate control'
        VISITATION = 'Visitation supervision', 'Visitation supervision'
        MEDICAL = 'Medical duty', 'Medical duty'
        KITCHEN = 'Kitchen supervision', 'Kitchen supervision'
        ESCORT = 'Escort', 'Escort'
        ADMIN = 'Administration', 'Administration'
        OTHER = 'Other', 'Other'

    staff_name = models.CharField(max_length=100)
    duty_type = models.CharField(max_length=30, choices=DutyType.choices)
    date = models.DateField(default=timezone.localdate)
    start_time = models.TimeField()
    end_time = models.TimeField(help_text='For a night shift the end time can be earlier than the start time.')
    location = models.CharField(max_length=100)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'start_time']
        verbose_name = 'duty schedule'

    def __str__(self):
        return f'{self.staff_name} - {self.duty_type} on {self.date}'

    def clean(self):
        if self.start_time and self.end_time and self.start_time == self.end_time:
            raise ValidationError({'end_time': 'The end time must be different from the start time.'})

    @property
    def is_overnight(self):
        return self.end_time < self.start_time

    @property
    def badge_class(self):
        return {
            self.DutyType.GUARD: 'soft-blue',
            self.DutyType.PATROL: 'soft-blue',
            self.DutyType.GATE: 'soft-slate',
            self.DutyType.VISITATION: 'soft-amber',
            self.DutyType.MEDICAL: 'soft-red',
            self.DutyType.KITCHEN: 'soft-green',
            self.DutyType.ESCORT: 'soft-violet',
            self.DutyType.ADMIN: 'soft-slate',
        }.get(self.duty_type, 'soft-slate')
