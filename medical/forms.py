from django import forms

from core.forms import BootstrapFormMixin, date_widget

from .models import MedicalRequest


class MedicalRequestForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = MedicalRequest
        fields = ['prisoner', 'request_date', 'medical_issue', 'priority', 'assigned_staff', 'status', 'notes']
        widgets = {
            'request_date': date_widget(),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }
