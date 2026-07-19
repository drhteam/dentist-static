"""Update settings to use SSL and send test email with professional template"""
import os, sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import django
django.setup()

from django.template import loader
from django.conf import settings
from apps.leads.models import Lead
from apps.templates.models import EmailTemplate
from apps.campaigns.models import Campaign, CampaignLead

# Step 1: Read the professional HTML template
template_path = os.path.join(os.path.dirname(__file__), '..', 'templates', 'emails', 'professional_email.html')
with open(template_path, 'r', encoding='utf-8') as f:
    professional_html = f.read()

print(f"Read professional template ({len(professional_html)} chars)")

# Step 2: Update the EmailTemplate in database
template_obj = EmailTemplate.objects.get(id=1)
template_obj.name = 'Professional Email Template'
template_obj.subject = 'Hello {{first_name}} - Important Update from Our Team'
template_obj.html_content = professional_html
template_obj.plain_text = """Hello {{first_name}},

This is an important update from our team.

{{message}}

To unsubscribe: {{unsubscribe_url}}

Best regards,
The Team"""
template_obj.is_active = True
template_obj.save()
print(f"✅ Updated template: {template_obj.name} (ID: {template_obj.id})")

# Step 3: Assign to campaign
campaign = Campaign.objects.get(id=2)
campaign.template = template_obj
campaign.save()
print(f"✅ Assigned template to campaign {campaign.id}")

# Step 4: Verify lead
lead = Lead.objects.get(email='hedob53142@fisedo.com')
print(f"✅ Lead: {lead.email}")

# Step 5: Verify the context variables match
import re
template_vars = set(re.findall(r'\{\{(\w+)\}\}', professional_html))
print(f"\nTemplate variables needed: {template_vars}")

# Step 6: Print the settings for sending
print(f"\nSettings:")
print(f"  EMAIL_HOST: {settings.EMAIL_HOST}")
print(f"  EMAIL_PORT: {settings.EMAIL_PORT}")
print(f"  EMAIL_USE_TLS: {settings.EMAIL_USE_TLS}")
print(f"  EMAIL_USE_SSL: {settings.EMAIL_USE_SSL}")
print(f"  SITE_URL: {settings.SITE_URL}")

print(f"\n✅ Ready! The professional email template is now configured.")
print(f"To send via settings update + send_campaign command, I'll update settings.py next.")