import logging
import uuid
from django.conf import settings
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone
from .models import EmailLog

logger = logging.getLogger('email_bot')


class EmailService:
    """Service to handle sending emails with tracking"""

    def generate_tracking_id(self):
        return str(uuid.uuid4())

    def get_tracking_pixel(self, tracking_id):
        """Generate tracking pixel URL"""
        return f"{settings.SITE_URL}/track/open/{tracking_id}/"

    def get_click_tracker_url(self, tracking_id, original_url):
        """Generate click tracking URL"""
        return f"{settings.SITE_URL}/track/click/{tracking_id}/?url={original_url}"

    def get_unsubscribe_url(self, email):
        """Generate unsubscribe URL"""
        return f"{settings.SITE_URL}/unsubscribe/{email}/"

    def send_email(self, campaign, lead, template, subject):
        """Send a single email with tracking"""
        tracking_id = self.generate_tracking_id()

        # Build context
        context = {
            'first_name': lead.first_name or '',
            'last_name': lead.last_name or '',
            'email': lead.email,
            'company': lead.company or '',
            'tracking_pixel': self.get_tracking_pixel(tracking_id),
            'unsubscribe_url': self.get_unsubscribe_url(lead.email),
            'subject': subject or campaign.subject,
        }

        # Render HTML content (replace placeholders in template)
        html_content = template.html_content
        for key, value in context.items():
            html_content = html_content.replace(f'{{{{ {key} }}}}', str(value))
            html_content = html_content.replace(f'{{{{{key}}}}}', str(value))

        # Process links for click tracking
        import re
        url_pattern = r'href="(https?://[^"]+)"'
        def replace_url(match):
            url = match.group(1)
            # Don't track unsubscribe links
            if 'unsubscribe' in url:
                return f'href="{url}"'
            return f'href="{self.get_click_tracker_url(tracking_id, url)}"'
        html_content = re.sub(url_pattern, replace_url, html_content)

        # Create email log
        email_log = EmailLog.objects.create(
            campaign=campaign,
            lead=lead,
            recipient_email=lead.email,
            subject=subject or campaign.subject,
            tracking_id=tracking_id,
            status='pending',
        )

        try:
            msg = EmailMultiAlternatives(
                subject=subject or campaign.subject,
                body=template.plain_text or '',
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[lead.email],
                headers={
                    'List-Unsubscribe': f'<{self.get_unsubscribe_url(lead.email)}>',
                    'X-Mailer': 'EmailBot',
                },
            )
            msg.attach_alternative(html_content, "text/html")

            if template.attachment:
                msg.attach_file(template.attachment.path)

            msg.send()

            email_log.status = 'sent'
            email_log.sent_at = timezone.now()
            email_log.save(update_fields=['status', 'sent_at'])

            # Update campaign counts
            campaign.sent_count = EmailLog.objects.filter(campaign=campaign, status='sent').count()
            campaign.save(update_fields=['sent_count'])

            return True

        except Exception as e:
            logger.error(f"Failed to send email to {lead.email}: {str(e)}")
            email_log.status = 'failed'
            email_log.error_message = str(e)
            email_log.save(update_fields=['status', 'error_message'])
            
            # Update campaign failed count
            campaign.failed_count = EmailLog.objects.filter(campaign=campaign, status='failed').count()
            campaign.save(update_fields=['failed_count'])
            
            return False

    def send_campaign(self, campaign):
        """Send a campaign to all its leads"""
        from apps.leads.models import Lead
        from apps.unsubscribes.models import UnsubscribedLead
        
        leads = campaign.leads.filter(status='pending')
        blacklisted_emails = set(
            Lead.objects.filter(status='blacklisted').values_list('email', flat=True)
        )
        unsubscribed_emails = set(
            UnsubscribedLead.objects.values_list('email', flat=True)
        )
        
        template = campaign.template
        template.render({})  # Warm up template if needed

        sent_count = 0
        failed_count = 0

        for lead in leads:
            if lead.email in blacklisted_emails or lead.email in unsubscribed_emails:
                lead.status = 'unsubscribed'
                lead.save(update_fields=['status'])
                continue

            success = self.send_email(campaign, lead, template, campaign.subject)
            if success:
                sent_count += 1
                lead.status = 'sent'
            else:
                failed_count += 1
                lead.status = 'failed'
            lead.sent_at = timezone.now()
            lead.save(update_fields=['status', 'sent_at'])

        # Finalize campaign
        campaign.status = 'completed'
        campaign.completed_at = timezone.now()
        campaign.save(update_fields=['status', 'completed_at'])

        logger.info(f"Campaign '{campaign.name}' completed. Sent: {sent_count}, Failed: {failed_count}")
        return {'sent': sent_count, 'failed': failed_count}