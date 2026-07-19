from django.test import TestCase
from apps.leads.models import Lead, BlacklistedLead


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