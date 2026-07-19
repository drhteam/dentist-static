"""Setup script for end-to-end test of the Email Bot system."""
import os
import sys

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')

import django
django.setup()

from apps.leads.models import Lead
from apps.templates.models import EmailTemplate
from apps.campaigns.models import Campaign, CampaignLead
from django.utils import timezone

# Step 1: Create test lead
lead, created = Lead.objects.get_or_create(
    email='hedob53142@fisedo.com',
    defaults={
        'first_name': 'Test',
        'last_name': 'User',
        'company': 'Fisedo Test',
        'document_id': 1,
        'status': 'pending'
    }
)
print(f"✅ Lead {'created' if created else 'already exists'}: {lead.email} (ID: {lead.id})")

# Step 2: Check if template exists, if not create one
template = EmailTemplate.objects.first()
if not template:
    template = EmailTemplate.objects.create(
        name='Test Template',
        subject='Test Email: Hello {{first_name}}',
        html_content='''
    <h1>Hello {{first_name}}!</h1>
    <p>This is a test email from the Email Bot system.</p>
    <p>Your email: {{email}}</p>
    <p>Company: {{company}}</p>
    <p><a href="https://example.com">Click here to test tracking</a></p>
    <p>If you wish to unsubscribe, click the link below.</p>
    <p style="font-size: 10px; color: #666;">
        <a href="{{unsubscribe_url}}">Unsubscribe</a>
    </p>
    ''',
        plain_text='Hello {{first_name}}! This is a test email from the Email Bot system.',
        is_active=True
    )
    print(f"✅ Template created: {template.name} (ID: {template.id})")
else:
    print(f"✅ Template already exists: {template.name} (ID: {template.id})")

# Step 3: Create Campaign
# First check if a campaign already exists for this lead
existing_campaign = Campaign.objects.filter(
    name__startswith='Test Campaign - hedob53142@fisedo.com'
).first()

if existing_campaign:
    campaign = existing_campaign
    print(f"ℹ️  Campaign already exists: {campaign.name} (ID: {campaign.id})")
    print(f"   Current status: {campaign.status}")
else:
    campaign = Campaign.objects.create(
        name='Test Campaign - hedob53142@fisedo.com',
        subject='Test Email: Hello {{first_name}}',
        template=template,
        status='draft',
        batch_size=1,
        total_leads=1,
        sent_count=0,
        failed_count=0,
        opened_count=0,
        clicked_count=0,
        bounced_count=0,
        unsubscribe_count=0,
        email_per_hour=50,
        email_per_day=450,
        throttle_per_minute=5,
        warmup_enabled=False,
        is_paused=False,
        current_document_id=1,
        last_processed_index=0
    )
    # Link lead via M2M
    campaign.leads.add(lead)
    print(f"✅ Campaign created: {campaign.name} (ID: {campaign.id})")

# Step 4: Create/update CampaignLead
campaign_lead, cl_created = CampaignLead.objects.get_or_create(
    campaign=campaign,
    lead=lead,
    defaults={
        'status': 'pending',
        'template_variant': 'A',
    }
)
if cl_created:
    print(f"✅ CampaignLead created: {campaign_lead.id} (status: {campaign_lead.status})")
else:
    # Reset to pending if already processed
    lead_count = CampaignLead.objects.filter(campaign=campaign).count()
    print(f"ℹ️  CampaignLead already exists (ID: {campaign_lead.id}, status: {campaign_lead.status})")
    
    if campaign_lead.status == 'sent':
        # Reset it for re-testing
        campaign_lead.status = 'pending'
        campaign_lead.sent_at = None
        campaign_lead.save()
        print(f"   → Reset CampaignLead status to 'pending'")
        
        # Also reset campaign stats
        campaign.sent_count = 0
        campaign.failed_count = 0
        campaign.opened_count = 0
        campaign.clicked_count = 0
        campaign.bounced_count = 0
        campaign.unsubscribe_count = 0
        campaign.status = 'draft'
        campaign.current_document_id = 1
        campaign.last_processed_index = 0
        campaign.save()
        print(f"   → Reset campaign stats")

print()
print("=" * 60)
print("SETUP COMPLETE - Ready for testing")
print("=" * 60)
print(f"  Lead email:       {lead.email} (ID: {lead.id})")
print(f"  Template ID:      {template.id}")
print(f"  Campaign ID:      {campaign.id}")
print(f"  CampaignLead ID:  {campaign_lead.id}")
print(f"  CampaignLead status: {campaign_lead.status}")
print()
print("To continue with testing:")
print(f"  python manage.py send_campaign --campaign_id={campaign.id} --dry-run")
print(f"  python manage.py send_campaign --campaign_id={campaign.id} --test --test-email=hedob53142@fisedo.com")
print(f"  python manage.py send_campaign --campaign_id={campaign.id} --batch-size=1")