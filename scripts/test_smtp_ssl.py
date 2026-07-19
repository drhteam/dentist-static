"""Test SMTP with SSL on port 465 - send the actual campaign email"""
import os
import sys
import smtplib
import uuid

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import django
django.setup()

from django.core.mail import EmailMultiAlternatives
from django.template import Template, Context
from django.conf import settings
from apps.leads.models import Lead
from apps.campaigns.models import Campaign, CampaignLead
from apps.email_engine.sender import EmailSender

# First check: ensure campaign has a template assigned
campaign = Campaign.objects.get(id=2)
if not campaign.template:
    from apps.templates.models import EmailTemplate
    template_obj = EmailTemplate.objects.filter(is_active=True).first()
    if template_obj:
        campaign.template = template_obj
        campaign.save()
        print(f"Assigned template '{template_obj.name}' to campaign {campaign.id}")

# Get lead and template
lead = Lead.objects.get(email='hedob53142@fisedo.com')
campaign = Campaign.objects.get(id=2)
template_obj = campaign.template
print(f"Lead: {lead.email}")
print(f"Campaign: {campaign.name}")
print(f"Template: {template_obj.name}")

# Build context
sender = EmailSender()
full_context = {
    'first_name': lead.first_name or '',
    'last_name': lead.last_name or '',
    'full_name': f"{lead.first_name or ''} {lead.last_name or ''}".strip(),
    'email': lead.email,
    'company': lead.company or '',
}

# Render
tracking_id = str(uuid.uuid4())
subject = sender._render_template(template_obj.subject, full_context)
html_body = sender._render_template(template_obj.html_content, full_context)

# Inject tracking
html_body = sender._inject_tracking_pixel(html_body, tracking_id)
html_body = sender._inject_unsubscribe_link(html_body, lead.email)
html_body = sender._wrap_click_links(html_body, tracking_id)

plain_text = template_obj.plain_text
if plain_text:
    plain_text = sender._render_template(plain_text, full_context)

# Send using direct SMTP_SSL on port 465
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 465
USER = 'mrgreatosagie@gmail.com'
PASSWORD = 'nxqnumppkucfvhcu'

msg = EmailMultiAlternatives(
    subject=subject,
    body=plain_text or html_body,
    from_email=USER,
    to=[lead.email],
)

if html_body and plain_text:
    msg.attach_alternative(html_body, "text/html")

msg_str = msg.message().as_string()

print(f"\nConnecting to {EMAIL_HOST}:{EMAIL_PORT}...")
server = smtplib.SMTP_SSL(EMAIL_HOST, EMAIL_PORT, timeout=30)
server.set_debuglevel(1)
server.ehlo()
server.login(USER, PASSWORD)
server.sendmail(USER, [lead.email], msg_str)
server.quit()

print("\n" + "=" * 60)
print("✅ EMAIL SENT SUCCESSFULLY!")
print("=" * 60)
print(f"To: {lead.email}")
print(f"Subject: {subject}")
print(f"Tracking ID: {tracking_id}")
print(f"Unsubscribe URL: {settings.SITE_URL}/unsubscribe/{lead.email}/")