from django.test import TestCase
from apps.email_engine.models import EmailLog, Bounce, Tracking


class EmailLogModelTest(TestCase):
    def setUp(self):
        self.email_log = EmailLog.objects.create(
            recipient_email='test@example.com',
            subject='Test Subject',
            tracking_id='test-tracking-123',
            status='pending',
        )

    def test_email_log_creation(self):
        self.assertEqual(str(self.email_log), 'test@example.com - pending')
        self.assertEqual(self.email_log.status, 'pending')
        self.assertIsNotNone(self.email_log.tracking_id)


class BounceModelTest(TestCase):
    def setUp(self):
        self.bounce = Bounce.objects.create(
            email='bounce@example.com',
            reason='Mailbox full',
            bounce_type='soft',
        )

    def test_bounce_creation(self):
        self.assertEqual(str(self.bounce), 'bounce@example.com - Soft Bounce')
        self.assertEqual(self.bounce.bounce_type, 'soft')


class TrackingModelTest(TestCase):
    def setUp(self):
        email_log = EmailLog.objects.create(
            recipient_email='track@example.com',
            subject='Track Test',
            tracking_id='track-123',
            status='sent',
        )
        self.tracking = Tracking.objects.create(
            email_log=email_log,
            tracking_type='open',
        )

    def test_tracking_creation(self):
        self.assertEqual(str(self.tracking), 'Open - track@example.com')