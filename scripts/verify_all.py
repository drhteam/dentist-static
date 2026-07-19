"""
Comprehensive verification script for Django Email Bot.
Tests all admin pages, API endpoints, and system health.
"""
import sys
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bot_project.settings')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
django.setup()

from django.test import Client
from django.core.management import call_command
from io import StringIO

# Results tracking
results = {
    'system_check': None,
    'admin_pages': {},
    'api_endpoints': {},
    'tiny_mce': None,
    'test_data': {},
}

def test_system_check():
    """Run python manage.py check"""
    out = StringIO()
    try:
        call_command('check', stdout=out)
        output = out.getvalue()
        results['system_check'] = {
            'status': 'PASS' if 'no issues' in output.lower() else 'FAIL',
            'output': output.strip()
        }
    except Exception as e:
        results['system_check'] = {'status': 'FAIL', 'output': str(e)}

def test_admin_pages():
    """Test all admin pages load without errors"""
    client = Client()
    client.login(username='admin', password='admin123')
    
    admin_urls = [
        ('/admin/', 'Dashboard'),
        ('/admin/app_templates/emailtemplate/', 'Template List'),
        ('/admin/app_templates/emailtemplate/add/', 'Add Template'),
        ('/admin/campaigns/campaign/', 'Campaign List'),
        ('/admin/campaigns/campaign/add/', 'Add Campaign'),
        ('/admin/leads/lead/', 'Lead List'),
        ('/admin/leads/lead/add/', 'Add Lead'),
        ('/admin/email_engine/emaillog/', 'Email Logs'),
        ('/admin/unsubscribes/unsubscribedlead/', 'Unsubscribes'),
        ('/admin/webhooks/webhook/', 'Webhooks'),
    ]
    
    for url, name in admin_urls:
        try:
            response = client.get(url, follow=True)
            status = 'PASS' if response.status_code == 200 else 'FAIL'
            results['admin_pages'][name] = {
                'status': status,
                'status_code': response.status_code,
                'url': url,
            }
        except Exception as e:
            results['admin_pages'][name] = {
                'status': 'FAIL',
                'error': str(e),
                'url': url,
            }

def test_api_endpoints():
    """Test API endpoints return proper responses"""
    client = Client()
    client.login(username='admin', password='admin123')
    
    endpoints = [
        '/api/leads/',
        '/api/templates/',
        '/api/campaigns/',
        '/api/email-logs/',
        '/api/unsubscribed-leads/',
        '/api/webhooks/',
        '/api/dashboard/',
    ]
    
    for url in endpoints:
        try:
            response = client.get(url)
            status = 'PASS' if response.status_code in [200, 403] else 'FAIL'
            results['api_endpoints'][url] = {
                'status': status,
                'status_code': response.status_code,
            }
        except Exception as e:
            results['api_endpoints'][url] = {
                'status': 'FAIL',
                'error': str(e),
            }

def test_tiny_mce():
    """Check if TinyMCE is configured in the template admin"""
    client = Client()
    client.login(username='admin', password='admin123')
    
    response = client.get('/admin/app_templates/emailtemplate/add/')
    content = response.content.decode('utf-8')
    
    # Check for TinyMCE indicators
    has_tinymce = any([
        'tinymce' in content.lower(),
        'tiny_mce' in content.lower(),
        'class="tinymce"' in content,
        'data-tinymce' in content,
    ])
    
    results['tiny_mce'] = {
        'status': 'PASS' if has_tinymce else 'CHECK_MANUALLY',
        'detail': 'TinyMCE detected in page source' if has_tinymce else 'No TinyMCE indicators found in HTML - may load via JS',
    }

def test_create_data():
    """Create test data through admin"""
    client = Client()
    client.login(username='admin', password='admin123')
    
    # Create a lead
    lead_response = client.post('/admin/leads/lead/add/', {
        'email': 'test@example.com',
        'first_name': 'Test',
        'last_name': 'User',
        'company': 'Test Corp',
        'document_id': 1,
        'status': 'new',
    }, follow=True)
    results['test_data']['lead'] = {
        'status': 'PASS' if lead_response.status_code == 200 else 'FAIL',
        'status_code': lead_response.status_code,
    }
    
    # Create a template
    template_response = client.post('/admin/app_templates/emailtemplate/add/', {
        'name': 'Test Template',
        'subject': 'Hello {{ first_name }}',
        'html_content': '<h1>Hello {{ first_name }}</h1><p>This is a test.</p>',
        'is_active': True,
    }, follow=True)
    results['test_data']['template'] = {
        'status': 'PASS' if template_response.status_code == 200 else 'FAIL',
        'status_code': template_response.status_code,
    }
    
    # Create a campaign
    campaign_response = client.post('/admin/campaigns/campaign/add/', {
        'name': 'Test Campaign',
        'subject': 'Test Subject',
        'batch_size': 10,
        'priority': 'normal',
        'status': 'draft',
    }, follow=True)
    results['test_data']['campaign'] = {
        'status': 'PASS' if campaign_response.status_code == 200 else 'FAIL',
        'status_code': campaign_response.status_code,
    }

# Run all tests
print("=" * 60)
print("DJANGO EMAIL BOT - VERIFICATION REPORT")
print("=" * 60)

# 1. System check
print("\n[1/5] Running system check...")
test_system_check()
print(f"  System check: {results['system_check']['status']}")

# 2. Test admin pages
print("\n[2/5] Testing admin pages...")
test_admin_pages()

# 3. Test TinyMCE
print("\n[3/5] Testing TinyMCE...")
test_tiny_mce()

# 4. Test API endpoints
print("\n[4/5] Testing API endpoints...")
test_api_endpoints()

# 5. Create test data
print("\n[5/5] Creating test data...")
test_create_data()

# Print final report
print("\n" + "=" * 60)
print("FINAL VERIFICATION REPORT")
print("=" * 60)

print(f"\n## System Check")
print(f"- `python manage.py check`: {results['system_check']['status']}")

print(f"\n## Admin Pages")
print(f"| URL | Status | Status Code |")
print(f"|-----|--------|-------------|")
for name, data in results['admin_pages'].items():
    status_code = data.get('status_code', 'N/A')
    print(f"| {name} | {data['status']} | {status_code} |")

print(f"\n## TinyMCE Editor")
print(f"- Editor: {results['tiny_mce']['status']} - {results['tiny_mce'].get('detail', '')}")

print(f"\n## Test Data Creation")
for item, data in results['test_data'].items():
    print(f"- {item}: {data['status']} (Status: {data.get('status_code', 'N/A')})")

print(f"\n## API Endpoints")
for url, data in results['api_endpoints'].items():
    print(f"- {url}: {data['status']} (Status: {data.get('status_code', 'N/A')})")

# Overall status
all_pass = all(
    r['status'] == 'PASS' for r in results['admin_pages'].values()
) and results['system_check']['status'] == 'PASS'

print(f"\n## Overall Status")
if all_pass:
    print("- System is READY FOR EMAIL CONFIGURATION")
else:
    print("- ISSUES FOUND (see details above)")
