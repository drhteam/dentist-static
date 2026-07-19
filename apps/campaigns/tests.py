from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.campaigns.models import Campaign
from apps.templates.models import EmailTemplate


class CampaignModelTest(TestCase):
    def setUp(self):
        self.template = EmailTemplate.objects.create(
            name='Test Template',
            subject='Test Subject',
            html_content='<p>Test</p>',
            is_active=True,
        )
        self.campaign = Campaign.objects.create(
            name='Test Campaign',
            subject='Campaign Subject',
            template=self.template,
            status='draft',
        )

    def test_campaign_creation(self):
        self.assertEqual(str(self.campaign), 'Test Campaign (Draft)')
        self.assertEqual(self.campaign.status, 'draft')

    def test_open_rate(self):
        self.assertEqual(self.campaign.open_rate(), 0.0)

    def test_click_rate(self):
        self.assertEqual(self.campaign.click_rate(), 0.0)

    def test_bounce_rate(self):
        self.assertEqual(self.campaign.bounce_rate(), 0.0)