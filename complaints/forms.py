from django import forms

from core.forms import BootstrapFormMixin, date_widget

from .models import Complaint


class ComplaintForm(BootstrapFormMixin, forms.ModelForm):
    """Used to record or correct a complaint."""

    class Meta:
        model = Complaint
        fields = ['prisoner', 'complaint_type', 'date_submitted', 'description', 'status', 'admin_response']
        widgets = {
            'date_submitted': date_widget(),
            'description': forms.Textarea(attrs={'rows': 4}),
            'admin_response': forms.Textarea(attrs={'rows': 3}),
        }


class ComplaintResponseForm(BootstrapFormMixin, forms.ModelForm):
    """Used on the complaint page: only the status and the administrator's reply."""

    class Meta:
        model = Complaint
        fields = ['status', 'admin_response']
        widgets = {'admin_response': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Write your reply to the prisoner…'})}

    def clean(self):
        cleaned = super().clean()
        finished = (Complaint.Status.RESOLVED, Complaint.Status.REJECTED)
        if cleaned.get('status') in finished and not (cleaned.get('admin_response') or '').strip():
            self.add_error('admin_response', 'Write a response before resolving or rejecting a complaint.')
        return cleaned
