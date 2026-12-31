from django.contrib import admin

from .models import VisitRequest


@admin.register(VisitRequest)
class VisitRequestAdmin(admin.ModelAdmin):
    list_display = ('visitor_name', 'prisoner', 'relationship', 'requested_date', 'requested_time', 'status')
    list_filter = ('status', 'relationship', 'requested_date')
    search_fields = ('visitor_name', 'prisoner__first_name', 'prisoner__last_name', 'prisoner__prisoner_id')
    autocomplete_fields = ('prisoner',)
