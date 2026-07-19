"""Update template with professional content"""
import os
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import django
django.setup()

from apps.templates.models import EmailTemplate
from apps.campaigns.models import Campaign

# Update the template to have professional content
template = EmailTemplate.objects.get(id=1)
template.name = 'Professional Email Template'
template.subject = 'Hello {{first_name}} - Important Update from Our Team'
template.html_content = '''
<h1>Hello {{first_name}}!</h1>
<p>This is a professionally designed email from your Email Bot system.</p>
<p>Your email: {{email}}</p>
<p>Company: {{company}}</p>
<p>We value your time and attention.</p>
<p><a href="{{cta_url}}">Learn More</a></p>
<p style="font-size: 10px; color: #666;">
    <a href="{{unsubscribe_url}}">Unsubscribe</a>
</p>
<img src="{{tracking_pixel}}" width="1" height="1" />
'''
template.plain_text = 'Hello {{first_name}}! This is a test email from the Email Bot system.'
template.is_active = True
template.save()
print(f'Updated template: {template.name} (ID: {template.id})')

# Assign template to campaign
campaign = Campaign.objects.get(id=2)
campaign.template = template
campaign.save()
print(f'Assigned template to campaign {campaign.id}')
print('Ready!')