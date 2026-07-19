from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Campaign


@admin.register(Campaign)
class CampaignAdmin(ModelAdmin):
    list_display = ['name', 'status', 'priority', 'total_leads', 'sent_count', 
                    'open_rate', 'click_rate', 'bounce_rate', 'scheduled_at']
    list_filter = ['status', 'priority', 'created_at']
    search_fields = ['name', 'subject']
    readonly_fields = ['total_leads', 'sent_count', 'opened_count', 'clicked_count',
                       'bounced_count', 'failed_count', 'started_at', 'completed_at',
                       'created_at', 'updated_at']
    filter_horizontal = ['leads']
    list_per_page = 25

    fieldsets = (
        ('Campaign Info', {
            'fields': ('name', 'subject', 'template', 'status', 'priority'),
        }),
        ('Leads', {
            'fields': ('leads',),
        }),
        ('Scheduling', {
            'fields': ('scheduled_at', 'started_at', 'completed_at'),
        }),
        ('Stats', {
            'fields': ('total_leads', 'sent_count', 'opened_count', 'clicked_count',
                       'bounced_count', 'failed_count'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
        }),
    )

    actions = ['start_campaign', 'pause_campaign', 'resume_campaign']

    def start_campaign(self, request, queryset):
        queryset.filter(status='draft').update(status='running')
    start_campaign.short_description = "Start selected campaigns"

    def pause_campaign(self, request, queryset):
        queryset.filter(status='running').update(status='paused')
    pause_campaign.short_description = "Pause selected campaigns"

    def resume_campaign(self, request, queryset):
        queryset.filter(status='paused').update(status='running')
    resume_campaign.short_description = "Resume selected campaigns"