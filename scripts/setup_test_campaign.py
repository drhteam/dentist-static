"""Setup script for test campaign - Creates template and campaign"""
import os
import sys

# Setup Django
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')

import django
django.setup()

from apps.leads.models import Lead
from apps.templates.models import EmailTemplate
from apps.campaigns.models import Campaign, CampaignLead

# Step 3: Get or create template
templates = EmailTemplate.objects.all()
if templates.exists():
    template = templates.first()
    print(f'Using existing template: {template.name} (ID: {template.id})')
else:
    template = EmailTemplate.objects.create(
        name='Test Template',
        subject='Test Email: Hello {{first_name}}',
        html_content="""
        <h1>Hello {{first_name}}!</h1>
        <p>This is a test email from the Email Bot system.</p>
        <p>Your email: {{email}}</p>
        <p>Company: {{company}}</p>
        <p><a href='https://example.com'>Click here to test tracking</a></p>
        <p style='font-size: 10px; color: #666;'>
            <a href='{{unsubscribe_url}}'>Unsubscribe</a>
        </p>
        """,
        plain_text='Hello {{first_name}}! This is a test email from the Email Bot system.',
        is_active=True
    )
    print(f'Created template: {template.name} (ID: {template.id})')

# Step 4: Create campaign
lead = Lead.objects.get(email='hedob53142@fisedo.com')
print(f'Lead found: {lead.email} (ID: {lead.id})')

# Check if campaign already exists
existing_campaigns = Campaign.objects.filter(name__icontains='hedob53142')
if existing_campaigns.exists():
    campaign = existing_campaigns.first()
    print(f'Campaign already exists: {campaign.name} (ID: {campaign.id})')
else:
    campaign = Campaign.objects.create(
        name='Test Campaign - hedob53142@fisedo.com',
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
    print(f'Created campaign: {campaign.name} (ID: {campaign.id})')

# Link lead to campaign
campaign_lead, created = CampaignLead.objects.get_or_create(
    campaign=campaign,
    lead=lead,
    defaults={'status': 'pending'}
)
print(f'CampaignLead: ID={campaign_lead.id}, status={campaign_lead.status} (Created: {created})')

print('\n--- Setup Complete ---')
print(f'Template ID: {template.id}')
print(f'Campaign ID: {campaign.id}')
print(f'Lead ID: {lead.id}')
print(f'Ready to send to: {lead.email}')