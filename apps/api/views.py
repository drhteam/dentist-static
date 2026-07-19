from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Count, Q

from apps.leads.models import Lead, BlacklistedLead
from apps.templates.models import EmailTemplate
from apps.campaigns.models import Campaign
from apps.email_engine.models import EmailLog, Bounce, Tracking
from apps.unsubscribes.models import UnsubscribedLead
from apps.webhooks.models import Webhook

from .serializers import (
    LeadSerializer, LeadImportSerializer, BlacklistedLeadSerializer,
    EmailTemplateSerializer, CampaignSerializer, CampaignStartSerializer,
    EmailLogSerializer, BounceSerializer, TrackingSerializer,
    UnsubscribedLeadSerializer, WebhookSerializer, DashboardStatsSerializer,
)


class LeadViewSet(viewsets.ModelViewSet):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    filterset_fields = ['status', 'document_id']
    search_fields = ['email', 'first_name', 'last_name', 'company']
    ordering_fields = ['created_at', 'email', 'status']

    @action(detail=False, methods=['post'])
    def bulk_import(self, request):
        serializer = LeadImportSerializer(data=request.data)
        if serializer.is_valid():
            emails = serializer.validated_data['emails']
            first_names = serializer.validated_data.get('first_names', [])
            last_names = serializer.validated_data.get('last_names', [])
            companies = serializer.validated_data.get('companies', [])
            document_id = serializer.validated_data.get('document_id', 1)

            created = 0
            existing = 0
            blacklisted = 0
            blacklisted_emails = set(BlacklistedLead.objects.values_list('email', flat=True))
            unsubscribed_emails = set(UnsubscribedLead.objects.values_list('email', flat=True))

            for i, email in enumerate(emails):
                if email in blacklisted_emails or email in unsubscribed_emails:
                    blacklisted += 1
                    continue

                _, was_created = Lead.objects.get_or_create(
                    email=email,
                    document_id=document_id,
                    defaults={
                        'first_name': first_names[i] if i < len(first_names) else None,
                        'last_name': last_names[i] if i < len(last_names) else None,
                        'company': companies[i] if i < len(companies) else None,
                    }
                )
                if was_created:
                    created += 1
                else:
                    existing += 1

            return Response({
                'created': created,
                'existing': existing,
                'blacklisted': blacklisted,
                'total': len(emails),
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        total = Lead.objects.count()
        by_status = Lead.objects.values('status').annotate(count=Count('id'))
        return Response({
            'total': total,
            'by_status': {item['status']: item['count'] for item in by_status},
        })


class BlacklistedLeadViewSet(viewsets.ModelViewSet):
    queryset = BlacklistedLead.objects.all()
    serializer_class = BlacklistedLeadSerializer
    search_fields = ['email', 'reason']


class EmailTemplateViewSet(viewsets.ModelViewSet):
    queryset = EmailTemplate.objects.all()
    serializer_class = EmailTemplateSerializer
    search_fields = ['name', 'subject']
    filterset_fields = ['is_active']

    @action(detail=True, methods=['post'])
    def render(self, request, pk=None):
        template = self.get_object()
        context = request.data.get('context', {})
        rendered_html = template.render(context)
        return Response({'html': rendered_html})


class CampaignViewSet(viewsets.ModelViewSet):
    queryset = Campaign.objects.all()
    serializer_class = CampaignSerializer
    search_fields = ['name', 'subject']
    filterset_fields = ['status', 'priority']
    ordering_fields = ['created_at', 'scheduled_at', 'priority']

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        campaign = self.get_object()
        if campaign.status != 'draft':
            return Response({'error': 'Campaign can only be started from draft status'},
                            status=status.HTTP_400_BAD_REQUEST)
        campaign.status = 'running'
        campaign.save()
        return Response(CampaignSerializer(campaign).data)

    @action(detail=True, methods=['post'])
    def pause(self, request, pk=None):
        campaign = self.get_object()
        if campaign.status != 'running':
            return Response({'error': 'Only running campaigns can be paused'},
                            status=status.HTTP_400_BAD_REQUEST)
        campaign.status = 'paused'
        campaign.save()
        return Response(CampaignSerializer(campaign).data)

    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        campaign = self.get_object()
        if campaign.status != 'paused':
            return Response({'error': 'Only paused campaigns can be resumed'},
                            status=status.HTTP_400_BAD_REQUEST)
        campaign.status = 'running'
        campaign.save()
        return Response(CampaignSerializer(campaign).data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        total = Campaign.objects.count()
        by_status = Campaign.objects.values('status').annotate(count=Count('id'))
        return Response({
            'total': total,
            'by_status': {item['status']: item['count'] for item in by_status},
        })


class EmailLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = EmailLog.objects.select_related('campaign', 'lead').all()
    serializer_class = EmailLogSerializer
    filterset_fields = ['status', 'campaign']
    search_fields = ['recipient_email', 'subject']
    ordering_fields = ['sent_at']


class BounceViewSet(viewsets.ModelViewSet):
    queryset = Bounce.objects.all()
    serializer_class = BounceSerializer
    search_fields = ['email', 'reason']
    filterset_fields = ['bounce_type']


class TrackingViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Tracking.objects.select_related('email_log').all()
    serializer_class = TrackingSerializer
    filterset_fields = ['tracking_type']
    ordering_fields = ['tracked_at']


class UnsubscribedLeadViewSet(viewsets.ModelViewSet):
    queryset = UnsubscribedLead.objects.all()
    serializer_class = UnsubscribedLeadSerializer
    search_fields = ['email', 'reason']


class WebhookViewSet(viewsets.ModelViewSet):
    queryset = Webhook.objects.all()
    serializer_class = WebhookSerializer
    search_fields = ['name', 'url']
    filterset_fields = ['status', 'event']


class DashboardStatsView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DashboardStatsSerializer

    def get(self, request, *args, **kwargs):
        data = {
            'total_leads': Lead.objects.count(),
            'total_campaigns': Campaign.objects.count(),
            'total_sent': EmailLog.objects.filter(status='sent').count(),
            'total_opened': EmailLog.objects.filter(status='opened').count(),
            'total_clicked': EmailLog.objects.filter(status='clicked').count(),
            'total_bounced': Bounce.objects.count(),
            'total_unsubscribed': UnsubscribedLead.objects.count(),
            'active_campaigns': Campaign.objects.filter(status='running').count(),
        }
        return Response(data)