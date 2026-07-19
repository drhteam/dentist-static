import requests
import json

BASE_URL = "http://127.0.0.1:8000"

# Test admin pages
admin_urls = [
    ('/admin/', 'Admin Dashboard'),
    ('/admin/app_templates/emailtemplate/', 'Template List'),
    ('/admin/app_templates/emailtemplate/add/', 'Add Template'),
    ('/admin/campaigns/campaign/', 'Campaign List'),
    ('/admin/campaigns/campaign/add/', 'Add Campaign'),
    ('/admin/leads/lead/', 'Lead List'),
    ('/admin/email_engine/emaillog/', 'Email Logs'),
    ('/admin/unsubscribes/unsubscribedlead/', 'Unsubscribes'),
    ('/admin/webhooks/webhook/', 'Webhooks'),
]

print("=" * 60)
print("ADMIN PAGE VERIFICATION")
print("=" * 60)

for path, name in admin_urls:
    url = f"{BASE_URL}{path}"
    try:
        r = requests.get(url, timeout=10)
        status = "PASS" if r.status_code == 200 else f"FAIL (HTTP {r.status_code})"
        print(f"  {name:30s} | {status}")
    except Exception as e:
        print(f"  {name:30s} | FAIL (Error: {e})")

print()
print("=" * 60)
print("API ENDPOINT VERIFICATION")
print("=" * 60)

api_urls = [
    '/api/leads/',
    '/api/templates/',
    '/api/campaigns/',
    '/api/email-logs/',
    '/api/unsubscribed-leads/',
    '/api/webhooks/',
    '/api/dashboard/',
]

for path in api_urls:
    url = f"{BASE_URL}{path}"
    try:
        r = requests.get(url, timeout=10)
        status = "PASS" if r.status_code == 200 else f"FAIL (HTTP {r.status_code})"
        try:
            data = r.json()
            count = len(data) if isinstance(data, list) else 'N/A'
            print(f"  {path:40s} | {status} | Items: {count}")
        except:
            print(f"  {path:40s} | {status} | (non-JSON response)")
    except Exception as e:
        print(f"  {path:40s} | FAIL (Error: {e})")

print()
print("=" * 60)
print("VERIFICATION COMPLETE")
print("=" * 60)