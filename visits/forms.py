from django import forms
from django.utils import timezone

from core.forms import BootstrapFormMixin, date_widget, time_widget

from .models import VisitRequest


class VisitRequestForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = VisitRequest
        fields = ['prisoner', 'visitor_name', 'visitor_phone', 'relationship',
                  'requested_date', 'requested_time', 'purpose', 'status', 'admin_notes']
        widgets = {
            'requested_date': date_widget(),
            'requested_time': time_widget(),
            'purpose': forms.Textarea(attrs={'rows': 3}),
            'admin_notes': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_requested_date(self):
        day = self.cleaned_data['requested_date']
        # Only block past dates for new requests, or when the date is being changed.
        date_changed = 'requested_date' in self.changed_data
        if (not self.instance.pk or date_changed) and day < timezone.localdate():
            raise forms.ValidationError('The visit date cannot be in the past.')
        return day
