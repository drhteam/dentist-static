import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')

import django
django.setup()

from apps.templates.models import EmailTemplate

t = EmailTemplate.objects.get(name='Campaign')
old_html = t.html_content
print("BEFORE FIX:")
print('has_load_static:', '{% load static %}' in old_html)
print('first_100:', repr(old_html[:100]))

# Remove {% load static %} tag - both wrapped in <p> and standalone
new_html = old_html.replace('<p>{% load static %}</p>', '')
new_html = new_html.replace('{% load static %}', '')

t.html_content = new_html
t.save()

# Re-read from DB to verify
t2 = EmailTemplate.objects.get(name='Campaign')
print("\nAFTER FIX:")
print('has_load_static:', '{% load static %}' in t2.html_content)
print('first_100:', repr(t2.html_content[:100]))
print('has_tracking_pixel:', 'tracking_pixel' in t2.html_content)
print('has_unsubscribe_url:', 'unsubscribe_url' in t2.html_content)