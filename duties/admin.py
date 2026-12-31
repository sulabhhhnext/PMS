from django.contrib import admin

from .models import DutySchedule


@admin.register(DutySchedule)
class DutyScheduleAdmin(admin.ModelAdmin):
    list_display = ('staff_name', 'duty_type', 'date', 'start_time', 'end_time', 'location')
    list_filter = ('duty_type', 'date')
    search_fields = ('staff_name', 'location')
    date_hierarchy = 'date'
