from django.test import TestCase
from apps.leads.models import Lead, BlacklistedLead
from apps.leads.utils import extract_name_from_email, build_greeting


class LeadModelTest(TestCase):
    def setUp(self):
        self.lead = Lead.objects.create(
            email='test@example.com',
            first_name='John',
            last_name='Doe',
            company='Test Corp',
        )

    def test_lead_creation(self):
        self.assertEqual(str(self.lead), 'test@example.com - Pending')
        self.assertEqual(self.lead.status, 'pending')

    def test_lead_defaults(self):
        self.assertIsNone(self.lead.sent_at)
        self.assertIsNone(self.lead.opened_at)


class BlacklistedLeadModelTest(TestCase):
    def setUp(self):
        self.blacklisted = BlacklistedLead.objects.create(
            email='spam@example.com',
            reason='Spam complaint'
        )

    def test_blacklisted_creation(self):
        self.assertEqual(str(self.blacklisted), 'spam@example.com')


class LeadUtilsTest(TestCase):
    def test_extract_name_from_email(self):
        self.assertEqual(extract_name_from_email('john.doe@example.com'), 'John Doe')
        self.assertEqual(extract_name_from_email('12345@example.com'), 'there')
        self.assertEqual(extract_name_from_email(''), 'there')

    def test_build_greeting(self):
        self.assertEqual(build_greeting('john', 'john.doe@example.com'), 'John')
        self.assertEqual(build_greeting(None, 'john.doe@example.com'), 'John Doe')
        self.assertEqual(build_greeting(None, '12345@example.com'), 'there')
