from django.contrib import admin

from .models import Complaint


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('complaint_id', 'prisoner', 'complaint_type', 'date_submitted', 'status')
    list_filter = ('status', 'complaint_type', 'date_submitted')
    search_fields = ('complaint_id', 'description', 'prisoner__first_name', 'prisoner__last_name', 'prisoner__prisoner_id')
    readonly_fields = ('complaint_id',)
    autocomplete_fields = ('prisoner',)
