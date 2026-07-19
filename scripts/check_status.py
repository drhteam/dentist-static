"""Check campaign and lead status"""
import os, sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import django
django.setup()
from apps.campaigns.models import Campaign, CampaignLead
from apps.leads.models import Lead
from apps.email_engine.models import EmailLog

campaign = Campaign.objects.get(id=2)
print(f'Campaign status: {campaign.status}')
print(f'Sent: {campaign.sent_count}, Failed: {campaign.failed_count}')

lead = Lead.objects.get(email='hedob53142@fisedo.com')
print(f'Lead status: {lead.status}')

cl = CampaignLead.objects.filter(campaign=campaign, lead=lead).first()
if cl:
    print(f'CampaignLead status: {cl.status}, error: {cl.error_message}')

# Check email logs
logs = EmailLog.objects.filter(recipient_email='hedob53142@fisedo.com').order_by('-sent_at')[:3]
for log in logs:
    print(f'EmailLog: status={log.status}, error={log.error_message}')