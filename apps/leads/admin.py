from django.contrib import admin
from unfold.admin import ModelAdmin
from import_export.admin import ImportExportModelAdmin
from .models import Lead, BlacklistedLead


@admin.register(Lead)
class LeadAdmin(ModelAdmin, ImportExportModelAdmin):
    list_display = ['email', 'first_name', 'last_name', 'company', 'status', 'sent_at']
    list_filter = ['status', 'created_at']
    search_fields = ['email', 'first_name', 'last_name', 'company']
    readonly_fields = ['created_at', 'updated_at']
    list_per_page = 50
    actions = ['mark_as_sent', 'mark_as_pending']

    def mark_as_sent(self, request, queryset):
        queryset.update(status='sent')
    mark_as_sent.short_description = "Mark selected leads as Sent"

    def mark_as_pending(self, request, queryset):
        queryset.update(status='pending')
    mark_as_pending.short_description = "Mark selected leads as Pending"


@admin.register(BlacklistedLead)
class BlacklistedLeadAdmin(ModelAdmin):
    list_display = ['email', 'reason', 'created_at']
    search_fields = ['email', 'reason']
    readonly_fields = ['created_at']