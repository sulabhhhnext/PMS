from django import forms

from core.forms import BootstrapFormMixin, date_widget, time_widget

from .models import DutySchedule


class DutyScheduleForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = DutySchedule
        fields = ['staff_name', 'duty_type', 'date', 'start_time', 'end_time', 'location', 'notes']
        widgets = {
            'date': date_widget(),
            'start_time': time_widget(),
            'end_time': time_widget(),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }
