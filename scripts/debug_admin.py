"""Debug script to check admin page errors"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
django.setup()

from django.test import Client
from django.conf import settings
from decouple import config

# Check what decouple is reading
print("ALLOWED_HOSTS from settings:", settings.ALLOWED_HOSTS)
print("DEBUG from settings:", settings.DEBUG)

c = Client(enforce_csrf_checks=False)
c.login(username='admin', password='admin123')

# Test Campaign list specifically
print("\n--- Testing /admin/campaigns/campaign/ ---")
resp = c.get('/admin/campaigns/campaign/', follow=True)
content = resp.content.decode('utf-8')
print(f"Status: {resp.status_code}")
if resp.status_code != 200:
    # Save full response
    with open('debug_campaign_response.html', 'w', encoding='utf-8') as f:
        f.write(content)
    import re
    if 'DisallowedHost' in content:
        val_match = re.search(r'<pre class="exception_value">(.*?)</pre>', content, re.DOTALL)
        if val_match:
            print(f"DisallowedHost error: {val_match.group(1)[:200]}")
    elif 'Traceback' in content or 'traceback' in content.lower():
        tb_match = re.search(r'<pre class="traceback">(.*?)</pre>', content, re.DOTALL)
        if tb_match:
            print(f"Traceback found (saved to debug_campaign_response.html)")
        else:
            print(f"Some error. First 500 chars:\n{content[:500]}")
    else:
        print(f"Unknown error. First 500 chars:\n{content[:500]}")
else:
    print("SUCCESS")

# Test API campaigns
print("\n--- Testing /api/campaigns/ ---")
resp2 = c.get('/api/campaigns/', follow=True)
print(f"Status: {resp2.status_code}")
if resp2.status_code not in [200, 403]:
    print(f"Response: {resp2.content.decode('utf-8')[:500]}")
else:
    print("SUCCESS")