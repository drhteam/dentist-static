import os
import sys
import re

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')

import django
django.setup()

from apps.templates.models import EmailTemplate

t = EmailTemplate.objects.get(name='Campaign')
html = t.html_content

print("=== Template Verification ===")
print('has_load_static:', '{% load static %}' in html)
print('has_tracking_pixel:', 'tracking_pixel' in html)
print('has_unsubscribe_url:', 'unsubscribe_url' in html)

# Find all {% static %} tags
static_tags = re.findall(r'\{%\s*static\s+[^%]+\%\}', html)
print('\n=== Remaining static tags ({}) ==='.format(len(static_tags)))
for tag in static_tags:
    print('  {}'.format(tag[:100]))

# Find all remaining Django tags
all_tags = re.findall(r'\{%[^%]+%\}', html)
print('\n=== All remaining Django template tags ({}) ==='.format(len(all_tags)))
for tag in all_tags:
    print(f'  {tag[:100]}')

print(f'\nTotal length: {len(html)} chars')
print('first_200:', repr(html[:200]))
print('last_200:', repr(html[-200:]))