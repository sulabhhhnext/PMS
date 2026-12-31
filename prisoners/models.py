import os
import uuid

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, RegexValidator
from django.db import IntegrityError, models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone

from core.utils import next_code

phone_validator = RegexValidator(
    r'^\+?[0-9\s\-()]{7,20}$',
    'Enter a valid phone number (digits, spaces, dashes, optional leading +).',
)


def prisoner_photo_path(instance, filename):
    """Save photos as media/prisoner_photos/<random>.jpg so file names can't clash or be guessed."""
    extension = os.path.splitext(filename)[1].lower()
    return f'prisoner_photos/{uuid.uuid4().hex}{extension}'


def validate_photo_size(uploaded_file):
    if uploaded_file.size > 3 * 1024 * 1024:
        raise ValidationError('The photo is too large. Please upload an image of 3 MB or less.')


class Prisoner(models.Model):
    class Gender(models.TextChoices):
        MALE = 'M', 'Male'
        FEMALE = 'F', 'Female'
        OTHER = 'O', 'Other'

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        RELEASED = 'RELEASED', 'Released'
        TRANSFERRED = 'TRANSFERRED', 'Transferred'
        PAROLE = 'PAROLE', 'On Parole'

    # --- identity -----------------------------------------------------------
    prisoner_id = models.CharField(
        'Prisoner ID', max_length=20, unique=True, blank=True,
        error_messages={'unique': 'A prisoner with this ID already exists.'},
        help_text='Leave blank to generate the next ID automatically (P001, P002 …).',
    )
    first_name = models.CharField(max_length=60)
    last_name = models.CharField(max_length=60)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=1, choices=Gender.choices)
    photo = models.ImageField(
        upload_to=prisoner_photo_path, blank=True,
        validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp']), validate_photo_size],
        help_text='JPG, PNG or WebP, up to 3 MB.',
    )

    # --- contact ------------------------------------------------------------
    address = models.TextField(blank=True)
    phone_number = models.CharField(max_length=20, blank=True, validators=[phone_validator])
    emergency_contact_name = models.CharField(max_length=100)
    emergency_contact_phone = models.CharField(max_length=20, validators=[phone_validator])

    # --- case ---------------------------------------------------------------
    offence = models.CharField(max_length=150)
    sentence_start = models.DateField('Sentence start date')
    sentence_end = models.DateField('Sentence end date')

    # --- custody ------------------------------------------------------------
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    cell_block = models.CharField('Cell / block', max_length=50, help_text='For example: Block A - Cell 12')
    admission_date = models.DateField(default=timezone.localdate)
    release_date = models.DateField('Release date', null=True, blank=True,
                                    help_text='The day the prisoner was actually released.')
    notes = models.TextField('Additional notes', blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['prisoner_id']

    def __str__(self):
        return f'{self.prisoner_id} - {self.full_name}'

    def get_absolute_url(self):
        return reverse('prisoners:detail', args=[self.pk])

    # --- validation (runs for forms AND the Django admin) --------------------
    def clean(self):
        errors = {}
        today = timezone.localdate()
        if self.date_of_birth and self.date_of_birth > today:
            errors['date_of_birth'] = 'Date of birth cannot be in the future.'
        if self.sentence_start and self.sentence_end and self.sentence_end < self.sentence_start:
            errors['sentence_end'] = 'The sentence end date cannot be before the start date.'
        if self.release_date and self.admission_date and self.release_date < self.admission_date:
            errors['release_date'] = 'The release date cannot be before the admission date.'
        if self.status == self.Status.RELEASED and not self.release_date:
            errors['release_date'] = 'Enter the release date for a released prisoner.'
        if errors:
            raise ValidationError(errors)

    # --- automatic ID -------------------------------------------------------
    def save(self, *args, **kwargs):
        if self.prisoner_id:
            return super().save(*args, **kwargs)
        # No ID given: generate one. If two admins save at the same instant and
        # pick the same number, the unique constraint rejects one and we retry.
        for _ in range(5):
            self.prisoner_id = next_code(Prisoner, 'prisoner_id', 'P')
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError:
                self.prisoner_id = ''
        raise IntegrityError('Could not generate a unique prisoner ID. Please try again.')

    # --- helpers used by templates ---------------------------------------------
    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    @property
    def initials(self):
        return f'{self.first_name[:1]}{self.last_name[:1]}'.upper()

    @property
    def age(self):
        """Calculated from the date of birth, so it never goes out of date."""
        today = timezone.localdate()
        dob = self.date_of_birth
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    @property
    def sentence_length(self):
        days = (self.sentence_end - self.sentence_start).days
        years = days // 365
        months = (days % 365) // 30
        parts = []
        if years:
            parts.append(f'{years} year{"s" if years != 1 else ""}')
        if months or not parts:
            parts.append(f'{months} month{"s" if months != 1 else ""}')
        return ' '.join(parts)

    @property
    def days_remaining(self):
        if self.status == self.Status.RELEASED:
            return 0
        return max((self.sentence_end - timezone.localdate()).days, 0)

    @property
    def sentence_progress(self):
        """0-100: how much of the sentence has been served."""
        total = (self.sentence_end - self.sentence_start).days
        if self.status == self.Status.RELEASED or total <= 0:
            return 100
        served = (timezone.localdate() - self.sentence_start).days
        return max(0, min(100, round(served * 100 / total)))

    @property
    def badge_class(self):
        return {
            self.Status.ACTIVE: 'soft-green',
            self.Status.RELEASED: 'soft-slate',
            self.Status.TRANSFERRED: 'soft-amber',
            self.Status.PAROLE: 'soft-violet',
        }.get(self.status, 'soft-slate')


@receiver(post_delete, sender=Prisoner)
def delete_photo_file(sender, instance, **kwargs):
    """When a prisoner is deleted, also remove the photo file from disk."""
    if instance.photo:
        instance.photo.delete(save=False)
