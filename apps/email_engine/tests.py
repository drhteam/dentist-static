from datetime import datetime, time as dt_time, timedelta

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.campaigns.models import Campaign
from apps.email_engine.models import EmailLog
from apps.email_engine.sender import EmailSender
from apps.email_engine.throttler import Throttler
from apps.leads.models import Lead
from apps.templates.models import EmailTemplate


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    DEFAULT_FROM_EMAIL='team.drharrington@gmail.com',
    SITE_URL='http://testserver',
)
class EmailSenderDeliverabilityTest(TestCase):
    def setUp(self):
        self.template = EmailTemplate.objects.create(
            name='Deliverability Template',
            subject='Hello {{ greeting }}',
            html_content='<p>Hello {{ greeting }},</p><p><a href="{{ unsubscribe_url }}">Unsubscribe</a></p>',
            plain_text='Hello {{ greeting }},',
            is_active=True,
        )
        self.campaign = Campaign.objects.create(
            name='Deliverability Campaign',
            subject='Hello {{ greeting }}',
            status='draft',
        )
        self.sender = EmailSender()

    def test_sender_formats_display_name_and_greeting(self):
        lead = Lead.objects.create(
            email='john.doe@example.com',
            first_name='',
            last_name='Doe',
            company='Test Corp',
        )
        start_len = len(mail.outbox)

        result = self.sender.send_campaign_email(
            lead=lead,
            template=self.template,
            campaign=self.campaign,
        )

        self.assertIsNotNone(result)
        self.assertEqual(len(mail.outbox), start_len + 1)
        sent_message = mail.outbox[-1]
        self.assertEqual(sent_message.from_email, 'Dr. Harrington <team.drharrington@gmail.com>')
        self.assertIn('Hello John Doe', sent_message.subject)
        self.assertIn('Hello John Doe', sent_message.body)
        self.assertIn('List-Unsubscribe', sent_message.extra_headers)
        self.assertIn('Message-ID', sent_message.extra_headers)

    def test_sender_falls_back_to_there_for_unusable_local_part(self):
        lead = Lead.objects.create(
            email='12345@example.com',
            first_name='',
            last_name='',
            company='Test Corp',
        )
        start_len = len(mail.outbox)

        result = self.sender.send_campaign_email(
            lead=lead,
            template=self.template,
            campaign=self.campaign,
        )

        self.assertIsNotNone(result)
        self.assertEqual(len(mail.outbox), start_len + 1)
        self.assertIn('Hello there', mail.outbox[-1].subject)

    def test_throttler_waits_around_90_seconds_between_campaign_sends(self):
        EmailLog.objects.create(
            campaign=self.campaign,
            lead=None,
            recipient_email='first@example.com',
            subject='Test',
            tracking_id='throttle-wait-test-1',
            status='sent',
            sent_at=timezone.now() - timedelta(seconds=30),
        )

        throttler = Throttler()
        wait_time = throttler.wait_for_next_slot(self.campaign)

        self.assertGreater(wait_time, 0)
        self.assertAlmostEqual(wait_time, 60, delta=5)
        self.assertFalse(throttler.can_send_campaign(self.campaign))

    def test_throttler_blocks_after_40_sends_in_a_hour(self):
        sent_at = timezone.now() - timedelta(minutes=10)
        EmailLog.objects.bulk_create([
            EmailLog(
                campaign=self.campaign,
                lead=None,
                recipient_email=f'hour-{idx}@example.com',
                subject='Test',
                tracking_id=f'hour-throttle-test-{idx}',
                status='sent',
                sent_at=sent_at,
            )
            for idx in range(40)
        ])

        throttler = Throttler()

        self.assertEqual(throttler.get_remaining_hour(self.campaign), 0)
        self.assertFalse(throttler.can_send_campaign(self.campaign))

    def test_throttler_blocks_after_350_sends_in_a_day(self):
        sent_at = datetime.combine(timezone.now().date(), dt_time(12, 0))
        EmailLog.objects.bulk_create([
            EmailLog(
                campaign=self.campaign,
                lead=None,
                recipient_email=f'day-{idx}@example.com',
                subject='Test',
                tracking_id=f'day-throttle-test-{idx}',
                status='sent',
                sent_at=sent_at,
            )
            for idx in range(350)
        ])

        throttler = Throttler()

        self.assertEqual(throttler.get_remaining_day(self.campaign), 0)
        self.assertFalse(throttler.can_send_campaign(self.campaign))
