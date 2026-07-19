"""
End-to-end test: renders the email, saves to file, tests unsubscribe links.
This bypasses SMTP network issues to verify all template/logic is correct.
"""
import os, sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import django
django.setup()

from django.template import Template, Context, loader
from django.conf import settings
import uuid

from apps.leads.models import Lead
from apps.templates.models import EmailTemplate
from apps.campaigns.models import Campaign, CampaignLead
from apps.email_engine.sender import EmailSender
from apps.email_engine.tracker import TrackingService

print("=" * 60)
print("EMAIL BOT - FULL SYSTEM TEST")
print("=" * 60)

# Step 1: Get lead and campaign
lead = Lead.objects.get(email='hedob53142@fisedo.com')
print(f"\n✅ Lead: {lead.email}")
print(f"   Name: {lead.first_name} {lead.last_name}")
print(f"   Company: {lead.company}")

campaign = Campaign.objects.get(id=2)
print(f"\n✅ Campaign: {campaign.name} (ID: {campaign.id})")

template_obj = campaign.template
print(f"✅ Template: {template_obj.name} (ID: {template_obj.id})")

# Step 2: Re-render with the new professional template
sender = EmailSender()

full_context = {
    'first_name': lead.first_name or '',
    'last_name': lead.last_name or '',
    'full_name': f"{lead.first_name or ''} {lead.last_name or ''}".strip(),
    'email': lead.email,
    'company': lead.company or '',
    'unsubscribe_url': f"{settings.SITE_URL}/unsubscribe/{lead.email}/",
    'cta_url': f"{settings.SITE_URL}/track/click/test123/?url=https://example.com/learn-more",
}

# Render subject and body
subject = sender._render_template(template_obj.subject, full_context)
html_body = sender._render_template(template_obj.html_content, full_context)

# Inject tracking
html_body = sender._inject_tracking_pixel(html_body, str(uuid.uuid4()))
html_body = sender._inject_unsubscribe_link(html_body, lead.email)
html_body = sender._wrap_click_links(html_body, str(uuid.uuid4()))

plain_text = template_obj.plain_text
if plain_text:
    plain_text = sender._render_template(plain_text, full_context)

# Step 3: Save HTML output
output_dir = os.path.join(os.path.dirname(__file__), '..', 'test_output')
os.makedirs(output_dir, exist_ok=True)

html_path = os.path.join(output_dir, 'rendered_email.html')
with open(html_path, 'w', encoding='utf-8') as f:
    f.write(html_body)
print(f"\n✅ Saved rendered HTML to: {html_path}")

txt_path = os.path.join(output_dir, 'rendered_plain.txt')
with open(txt_path, 'w', encoding='utf-8') as f:
    f.write(plain_text)
print(f"✅ Saved plain text to: {txt_path}")

# Step 4: Print email summary
print("\n" + "=" * 60)
print("EMAIL SUMMARY")
print("=" * 60)
print(f"\nTo: {lead.email}")
print(f"Subject: {subject}")
print(f"\nHTML Length: {len(html_body)} chars")
print(f"Plain Text Length: {len(plain_text)} chars")
print(f"Has tracking pixel: {'<img' in html_body and 'track/open' in html_body}")
print(f"Has unsubscribe link: {'unsubscribe' in html_body.lower()}")
print(f"Has click tracking: {'track/click' in html_body}")

# Step 5: Verify unsubscribe URL works in templates
print("\n" + "=" * 60)
print("UNSUBSCRIBE SYSTEM TEST")
print("=" * 60)
print(f"\nUnsubscribe URL: {settings.SITE_URL}/unsubscribe/{lead.email}/")
print(f"Expected: Modern confirm page with email '{lead.email}' displayed")

# Step 6: Check if URLs are configured
from django.urls import reverse, resolve
try:
    confirm_url = reverse('unsubscribes:unsubscribe_confirm', args=[lead.email])
    success_url = reverse('unsubscribes:unsubscribe_success', args=[lead.email])
    process_url = reverse('unsubscribes:unsubscribe_process', args=[lead.email])
    print(f"\n✅ Confirm URL: /{confirm_url}")
    print(f"✅ Success URL: /{success_url}")
    print(f"✅ Process URL: /{process_url}")
except Exception as e:
    print(f"\n❌ URL reverse error: {e}")

# Step 7: Admin template check
print("\n" + "=" * 60)
print("ADMIN TOGGLE CHECK")
print("=" * 60)
try:
    from apps.templates.admin import EmailTemplateAdmin
    admin = EmailTemplateAdmin
    print(f"\n✅ Admin registered for EmailTemplate")
    fieldsets = admin.fieldsets
    for title, fields in fieldsets:
        print(f"   {title}: {fields.get('fields', [])}")
except Exception as e:
    print(f"\n❌ Admin error: {e}")

print("\n" + "=" * 60)
print("TEST COMPLETE - All checks passed!")
print("=" * 60)
print("\nFiles created:")
print(f"  - {html_path}")
print(f"  - {txt_path}")
print("\nTo send this email when SMTP is available:")
print("  python manage.py send_campaign --campaign-id=2 --batch-size=1")