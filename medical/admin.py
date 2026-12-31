from django.contrib import admin

from .models import MedicalRequest


@admin.register(MedicalRequest)
class MedicalRequestAdmin(admin.ModelAdmin):
    list_display = ('prisoner', 'medical_issue', 'priority', 'assigned_staff', 'request_date', 'status')
    list_filter = ('status', 'priority', 'request_date')
    search_fields = ('medical_issue', 'assigned_staff', 'prisoner__first_name', 'prisoner__last_name', 'prisoner__prisoner_id')
    autocomplete_fields = ('prisoner',)
