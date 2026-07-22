import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['DJANGO_SETTINGS_MODULE'] = 'bot_project.settings'

import django
django.setup()

from apps.campaigns.models import Campaign, CampaignLead
from apps.leads.models import Lead

print("=== ALL CAMPAIGNS ===")
for c in Campaign.objects.all().order_by('-created_at'):
    print(f"  ID {c.id}: {c.name} | Status: {c.status} | Template: {c.template_id}")

print("\n=== ALL LEADS ===")
for l in Lead.objects.all().order_by('id')[:10]:
    print(f"  ID {l.id}: {l.email} | Name: {l.first_name} {l.last_name} | Doc: {l.document_id}")

print("\n=== ALL CAMPAIGN LEADS ===")
for cl in CampaignLead.objects.all().select_related('campaign', 'lead')[:10]:
    print(f"  Campaign {cl.campaign_id} - Lead {cl.lead_id} ({cl.lead.email}): {cl.status}")