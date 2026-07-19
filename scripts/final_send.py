"""Final send - use professional template with SSL, send to hedob53142@fisedo.com"""
import os
import sys
import smtplib
import uuid
import re
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import django
django.setup()

from django.template import loader
from django.conf import settings
from apps.leads.models import Lead
from apps.templates.models import EmailTemplate
from apps.campaigns.models import Campaign, CampaignLead

# Get data
lead = Lead.objects.get(email='hedob53142@fisedo.com')
campaign = Campaign.objects.get(id=2)
template_obj = EmailTemplate.objects.get(id=1)

print(f"Lead: {lead.email}")
print(f"Campaign: {campaign.name}")
print(f"Template: {template_obj.name}")

# Build rich context for professional template
full_context = {
    'first_name': lead.first_name or 'Valued Customer',
    'last_name': lead.last_name or '',
    'full_name': f"{lead.first_name or ''} {lead.last_name or ''}".strip() or 'Valued Customer',
    'email': lead.email,
    'company': lead.company or 'Your Company',
    'company_name': 'Email Bot Systems',
    'headline': 'Important Update About Your Account',
    'message': "We're excited to share some important updates with you. Our team has been working hard to improve your experience, and we have some exciting new features to announce.",
    'highlight': 'Your account is in good standing. New features are being rolled out this week.',
    'details': "As part of our ongoing commitment to providing the best service possible, we've made several improvements to our platform. These updates include enhanced security features, a redesigned user interface, and new automation capabilities.",
    'cta_url': 'https://example.com/dashboard',
    'subject': f"Hello {lead.first_name or 'there'} - Important Update from Email Bot Systems",
}

# Render the professional template
html_body = loader.render_to_string('emails/professional_email.html', full_context)

# Clean up any remaining Django template variables
html_body = re.sub(r'\{\{\s*\w+\s*(?:\|[^}]*)?\}\}', '', html_body)

# Generate tracking ID
tracking_id = str(uuid.uuid4())

# Inject tracking pixel
tracking_pixel_url = f"{settings.SITE_URL}/track/open/{tracking_id}/"
html_body = html_body.replace('{{ tracking_pixel }}', tracking_pixel_url)

# Inject unsubscribe URL
unsubscribe_url = f"{settings.SITE_URL}/unsubscribe/{lead.email}/"
html_body = html_body.replace('{{ unsubscribe_url }}', unsubscribe_url)

# Inject click tracking for links (but not tracking pixel or unsubscribe)
html_body = re.sub(
    r'href="((?!' + re.escape(settings.SITE_URL) + r')[^"]+)"',
    lambda m: f'href="{settings.SITE_URL}/track/click/{tracking_id}/?url={m.group(1)}"',
    html_body
)

# Build plain text
plain_text = f"""Hello {lead.first_name or 'Valued Customer'},

{full_context['message']}

Quick Summary: {full_context['highlight']}

{full_context['details']}

To unsubscribe: {unsubscribe_url}

Best regards,
Email Bot Systems"""

# Create email message properly with MIMEText to avoid encoding issues
msg = MIMEMultipart('alternative')
msg['Subject'] = full_context['subject']
msg['From'] = 'mrgreatosagie@gmail.com'
msg['To'] = lead.email
msg['Message-ID'] = f'<{tracking_id}@gmail.com>'
msg['List-Unsubscribe'] = f'<{unsubscribe_url}>'

# Attach plain text first (as utf-8)
msg.attach(MIMEText(plain_text, 'plain', 'utf-8'))

# Attach HTML (as utf-8)
msg.attach(MIMEText(html_body, 'html', 'utf-8'))

print(f"\n Sending professional email via SSL port 465...")
print(f"   Subject: {full_context['subject']}")
print(f"   To: {lead.email}")
print(f"   HTML size: {len(html_body)} chars")
print(f"   Plain size: {len(plain_text)} chars")

# Connect and send
server = smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=30)
server.set_debuglevel(1)
server.ehlo()
server.login('mrgreatosagie@gmail.com', 'nxqnumppkucfvhcu')
server.sendmail('mrgreatosagie@gmail.com', [lead.email], msg.as_string())
server.quit()

print("\n" + "=" * 60)
print(" PROFESSIONAL EMAIL SENT SUCCESSFULLY!")
print("=" * 60)
print(f"   To: {lead.email}")
print(f"   Tracking ID: {tracking_id}")
print(f"   Unsubscribe: {unsubscribe_url}")
print(f"\nNext steps:")
print(f"   1. Check your inbox at hedob53142@fisedo.com")
print(f"   2. Click the unsubscribe link to test the modern unsubscribe page")
print(f"   3. Verify the unsubscribe page loads with the proper design")