import re

from django import forms
from django.core.files.storage import default_storage
from django.utils import timezone

from core.forms import BootstrapFormMixin, date_widget

from .models import Prisoner


class PrisonerForm(BootstrapFormMixin, forms.ModelForm):
    remove_photo = forms.BooleanField(required=False, label='Remove the current photo')

    class Meta:
        model = Prisoner
        fields = [
            'prisoner_id', 'first_name', 'last_name', 'date_of_birth', 'gender', 'photo',
            'address', 'phone_number', 'emergency_contact_name', 'emergency_contact_phone',
            'offence', 'sentence_start', 'sentence_end',
            'status', 'cell_block', 'admission_date', 'release_date', 'notes',
        ]
        widgets = {
            'date_of_birth': date_widget(),
            'sentence_start': date_widget(),
            'sentence_end': date_widget(),
            'admission_date': date_widget(),
            'release_date': date_widget(),
            'photo': forms.FileInput(attrs={'accept': 'image/png,image/jpeg,image/webp'}),
            'address': forms.Textarea(attrs={'rows': 2}),
            'notes': forms.Textarea(attrs={'rows': 3}),
            'prisoner_id': forms.TextInput(attrs={'placeholder': 'Auto-generated'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['date_of_birth'].widget.attrs['max'] = timezone.localdate().isoformat()
        self._old_photo = self.instance.photo.name if self.instance.pk else ''
        if self.instance.pk:
            # An ID never changes once it exists.
            self.fields['prisoner_id'].disabled = True
            self.fields['prisoner_id'].help_text = 'The prisoner ID cannot be changed.'

    def clean_prisoner_id(self):
        value = (self.cleaned_data.get('prisoner_id') or '').strip().upper()
        if value and not re.fullmatch(r'[A-Z0-9-]{2,20}', value):
            raise forms.ValidationError('Use only letters, numbers and dashes (for example P041).')
        return value            # uniqueness is then checked by Django automatically

    def save(self, commit=True):
        prisoner = super().save(commit=False)
        if self.cleaned_data.get('remove_photo') and 'photo' not in self.files:
            prisoner.photo = ''
        prisoner.save()
        # If the photo was replaced or removed, delete the old file from disk.
        if self._old_photo and prisoner.photo.name != self._old_photo:
            default_storage.delete(self._old_photo)
        return prisoner
