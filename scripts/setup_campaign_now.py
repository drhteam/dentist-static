"""Setup campaign for sending test emails"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')

import django
django.setup()

from apps.leads.models import Lead
from apps.campaigns.models import Campaign, CampaignLead
from apps.templates.models import EmailTemplate

# Update all 5 leads with document_id=1
updated = Lead.objects.filter(document_id__isnull=True).update(document_id=1)
print(f'Updated {updated} leads with document_id=1')

# Get the template
template = EmailTemplate.objects.get(id=3)
print(f'Using template: {template.name} (ID: {template.id})')

# Set up Campaign 1 (draft) - assign template and link leads
c1 = Campaign.objects.get(id=1)
c1.template = template
c1.batch_size = 5
c1.current_document_id = 1
c1.last_processed_index = 0
c1.save()
print(f'Campaign 1 template assigned: {c1.template.name}')

# Link all 5 leads to Campaign 1 via CampaignLead
leads = Lead.objects.filter(document_id=1)
print(f'Found {leads.count()} leads for document 1')
for lead in leads:
    cl, created = CampaignLead.objects.get_or_create(
        campaign=c1,
        lead=lead,
        defaults={'status': 'pending'}
    )
    print(f'  Linked lead {lead.email} -> status={cl.status} (created={created})')

print()
print('=== FINAL STATE ===')
c1.refresh_from_db()
print(f'Campaign 1: Leads={c1.leads.count()}, Template={c1.template.name}, Status={c1.status}')
print(f'All leads with doc_id=1: {Lead.objects.filter(document_id=1).count()}')