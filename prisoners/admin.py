from django.contrib import admin
from django.utils.html import format_html

from .models import Prisoner


@admin.register(Prisoner)
class PrisonerAdmin(admin.ModelAdmin):
    list_display = ('prisoner_id', 'full_name', 'gender', 'offence', 'status', 'cell_block', 'sentence_end', 'photo_preview')
    list_filter = ('status', 'gender', 'cell_block')
    search_fields = ('prisoner_id', 'first_name', 'last_name', 'offence')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'admission_date'

    @admin.display(description='Photo')
    def photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" style="height:32px;width:32px;border-radius:50%;object-fit:cover">', obj.photo.url)
        return '-'
