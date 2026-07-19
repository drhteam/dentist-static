"""Send campaign emails with resume and multi-document support"""
import logging
import random
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.db import transaction
from django.db.models import Q, Count, F

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Send a campaign to all assigned leads with resume/multi-document support"

    def add_arguments(self, parser):
        parser.add_argument('campaign_id', type=int, help='Campaign ID to send')
        parser.add_argument(
            '--batch-size',
            type=int,
            default=None,
            help='Override batch size (default: use campaign setting)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simulate sending without actually sending emails'
        )
        parser.add_argument(
            '--resume',
            action='store_true',
            help='Resume sending for a previously started campaign (auto-detected)'
        )
        parser.add_argument(
            '--test',
            action='store_true',
            help='Test mode - send to test email only'
        )
        parser.add_argument(
            '--test-email',
            type=str,
            help='Email address for test mode (requires --test)'
        )

    def handle(self, *args, **options):
        campaign_id = options['campaign_id']
        batch_size_override = options['batch_size']
        dry_run = options['dry_run']
        test_mode = options.get('test', False)
        test_email = options.get('test_email', None)

        from apps.campaigns.models import Campaign, CampaignLead
        from apps.leads.models import Lead, BlacklistedLead
        from apps.unsubscribes.models import UnsubscribedLead
        from apps.email_engine.sender import EmailSender
        from apps.email_engine.models import EmailLog
        from apps.templates.renderer import TemplateRenderer
        from apps.email_engine.throttler import Throttler
        from apps.email_engine.warmup import WarmupManager

        try:
            campaign = Campaign.objects.get(pk=campaign_id)
        except Campaign.DoesNotExist:
            raise CommandError(f'Campaign with ID {campaign_id} does not exist.')

        # --- Validity checks ---
        if campaign.is_paused:
            self.stdout.write(self.style.WARNING(
                f'Campaign "{campaign.name}" is paused. Unpause to resume.'
            ))
            return

        if campaign.status == 'completed':
            self.stdout.write(self.style.WARNING(
                f'Campaign "{campaign.name}" is already completed.'
            ))
            return

        if campaign.status == 'running' and not options.get('resume'):
            # Auto-detect resume mode
            processed_count = CampaignLead.objects.filter(
                campaign=campaign, status='sent'
            ).count()
            if processed_count > 0:
                self.stdout.write(
                    f'Campaign has {processed_count} already sent. Auto-resuming.'
                )
            # Continue regardless - let it resume

        if campaign.status == 'draft':
            campaign.status = 'running'
            campaign.started_at = timezone.now()
            campaign.save(update_fields=['status', 'started_at', 'updated_at'])
            self.stdout.write(self.style.SUCCESS(f'Campaign "{campaign.name}" started.'))

        sender = EmailSender()

        # --- Test mode: send only to test email ---
        if test_mode:
            if not test_email:
                self.stderr.write('--test-email is required when using --test')
                return
            self.send_test_email(campaign, test_email, sender)
            return

        # --- Setup ---
        batch_size = batch_size_override or campaign.batch_size
        template_a = campaign.template
        template_b = campaign.template_b
        use_ab_testing = template_b is not None

        if not template_a:
            raise CommandError(f'Campaign "{campaign.name}" has no template assigned.')

        # Get unsubscribed emails to exclude
        unsubscribed_emails = set(
            UnsubscribedLead.objects.values_list('email', flat=True)
        )

        # Get blacklisted lead IDs to exclude
        blacklisted_ids = set(
            BlacklistedLead.objects.values_list('lead_ptr_id', flat=True)
        )

        # --- Multi-document processing loop ---
        max_document_id = (
            Lead.objects.aggregate(max_doc=Count('document_id', distinct=True))
            ['max_doc'] or 1
        )

        self.stdout.write(
            f'Campaign: "{campaign.name}"\n'
            f'  Status: {campaign.get_status_display()}\n'
            f'  Batch size: {batch_size}\n'
            f'  A/B Testing: {"Enabled (templates A + B)" if use_ab_testing else "Disabled"}\n'
            f'  Documents: {campaign.current_document_id} to {max_document_id}\n'
            f'  Last processed lead ID: {campaign.last_processed_index}\n'
            f'  Dry run: {dry_run}'
        )

        total_processed = 0
        total_sent = 0
        total_failed = 0

        # Process documents sequentially (resuming from current_document_id)
        for doc_id in range(campaign.current_document_id, max_document_id + 1):
            # Update current document
            campaign.current_document_id = doc_id
            campaign.save(update_fields=['current_document_id', 'updated_at'])

            self.stdout.write(f'\n--- Processing Document {doc_id} ---')

            # Get leads for this document, excluding already sent
            sent_lead_ids = set(
                CampaignLead.objects.filter(
                    campaign=campaign,
                    status='sent'
                ).values_list('lead_id', flat=True)
            )

            # Skip past last_processed_index if resuming
            leads_qs = Lead.objects.filter(document_id=doc_id)
            if campaign.last_processed_index > 0:
                leads_qs = leads_qs.filter(id__gt=campaign.last_processed_index)

            # Exclude already sent, blacklisted, unsubscribed
            leads = []
            for lead in leads_qs.order_by('id'):
                if lead.id in sent_lead_ids:
                    continue
                if lead.id in blacklisted_ids:
                    continue
                if lead.email in unsubscribed_emails:
                    continue
                leads.append(lead)

            total_in_doc = len(leads)
            self.stdout.write(
                f'  Leads to process: {total_in_doc} '
                f'(skipped already sent/blacklisted/unsubscribed)'
            )

            if total_in_doc == 0:
                self.stdout.write(f'  Document {doc_id} has no pending leads. Moving on.')
                campaign.last_processed_index = 0
                campaign.save(update_fields=['last_processed_index', 'updated_at'])
                continue

            if dry_run:
                self.stdout.write(f'  [DRY RUN] Would send {total_in_doc} emails')
                total_processed += total_in_doc
                continue

            # Process in batches
            doc_sent = 0
            doc_failed = 0

            for batch_start in range(0, total_in_doc, batch_size):
                batch = leads[batch_start:batch_start + batch_size]
                batch_end = min(batch_start + batch_size, total_in_doc)

                self.stdout.write(
                    f'  Batch {batch_start + 1}-{batch_end}/{total_in_doc}'
                )

                for lead in batch:
                    # --- Rate limiting checks ---
                    if not self._check_rate_limits(campaign):
                        self.stdout.write(
                            self.style.WARNING('Rate limit reached. Pausing campaign.')
                        )
                        campaign.is_paused = True
                        campaign.save(update_fields=['is_paused', 'updated_at'])
                        self._finalize(campaign, total_sent, total_failed)
                        return

                    # Check warmup limits
                    if campaign.warmup_enabled:
                        warmup_limit = WarmupManager.get_daily_limit(campaign)
                        if campaign.sent_count >= warmup_limit:
                            self.stdout.write(
                                f'Warmup limit reached ({warmup_limit}). Pausing.'
                            )
                            campaign.is_paused = True
                            campaign.save(update_fields=['is_paused', 'updated_at'])
                            self._finalize(campaign, total_sent, total_failed)
                            return

                    # --- A/B testing: pick template variant ---
                    if use_ab_testing and random.random() < campaign.split_ratio:
                        template = template_b
                        variant = 'B'
                    else:
                        template = template_a
                        variant = 'A'

                    # --- Create/get CampaignLead record ---
                    campaign_lead, created = CampaignLead.objects.get_or_create(
                        campaign=campaign,
                        lead=lead,
                        defaults={
                            'status': 'pending',
                            'template_variant': variant,
                        }
                    )

                    # Skip if already sent in this campaign
                    if campaign_lead.status == 'sent':
                        continue

                    try:
                        # Render template with lead data
                        from apps.templates.renderer import TemplateRenderer
                        rendered = TemplateRenderer.render_for_lead(
                            lead=lead,
                            template=template,
                            campaign=campaign,
                        )

                        # Send email
                        result = sender.send_campaign_email(
                            lead=lead,
                            template=template,
                            campaign=campaign,
                            context={
                                'subject': rendered['subject'],
                                'html_content': rendered['html'],
                                'plain_content': rendered['plain'],
                            },
                        )

                        if result and getattr(result, 'status', None) in ('sent', 'delivered'):
                            # Success
                            campaign_lead.status = 'sent'
                            campaign_lead.sent_at = timezone.now()
                            campaign_lead.template_variant = variant
                            campaign_lead.save()

                            # Update campaign counts
                            Campaign.objects.filter(pk=campaign.pk).update(
                                sent_count=F('sent_count') + 1,
                                last_processed_index=lead.id,
                            )
                            doc_sent += 1

                        else:
                            # Failed - will retry
                            raise Exception(
                                f'Email send returned status: {getattr(result, "status", "unknown")}'
                            )

                    except Exception as e:
                        logger.error(
                            "Failed to send to %s (lead %d): %s",
                            lead.email, lead.pk, str(e)
                        )
                        campaign_lead.retry_count = F('retry_count') + 1
                        campaign_lead.error_message = str(e)[:500]
                        campaign_lead.save()

                        # If retries exhausted, mark as failed
                        campaign_lead.refresh_from_db()
                        if campaign_lead.retry_count >= 3:
                            campaign_lead.status = 'failed'
                            campaign_lead.save()
                            Campaign.objects.filter(pk=campaign.pk).update(
                                failed_count=F('failed_count') + 1,
                            )
                            doc_failed += 1

                    total_processed += 1

                # After batch: update stats
                campaign.refresh_from_db()
                self.stdout.write(
                    f'    Progress: {doc_sent} sent, {doc_failed} failed '
                    f'(total sent: {campaign.sent_count})'
                )

            # Document complete - reset last_processed_index for next document
            campaign.last_processed_index = 0
            campaign.save(update_fields=['last_processed_index', 'updated_at'])
            total_sent += doc_sent
            total_failed += doc_failed

            self.stdout.write(
                self.style.SUCCESS(f'  Document {doc_id} complete! Sent: {doc_sent}, Failed: {doc_failed}')
            )

        # --- All documents processed ---
        self._finalize(campaign, total_sent, total_failed)

    def send_test_email(self, campaign, test_email, sender):
        """Send a single test email to verify the system is working."""
        from apps.leads.models import Lead
        from apps.templates.renderer import TemplateRenderer

        # Find or create a temporary lead for the test email
        lead, created = Lead.objects.get_or_create(
            email=test_email,
            defaults={
                'first_name': 'Test',
                'last_name': 'User',
                'company': 'Test Company',
                'document_id': 1,
                'status': 'pending',
            }
        )

        self.stdout.write(f'Sending test email to: {test_email}')

        try:
            # Render template
            rendered = TemplateRenderer.render_for_lead(
                lead=lead,
                template=campaign.template,
                campaign=campaign,
            )

            # Send via the sender engine
            result = sender.send_campaign_email(
                lead=lead,
                template=campaign.template,
                campaign=campaign,
                context={
                    'subject': rendered['subject'],
                    'html_content': rendered['html'],
                    'plain_content': rendered['plain'],
                },
            )

            if result and getattr(result, 'status', None) in ('sent', 'delivered'):
                self.stdout.write(self.style.SUCCESS('Test email sent successfully'))
            else:
                status = getattr(result, 'status', 'unknown')
                self.stdout.write(self.style.WARNING(f'Test email status: {status}'))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f'Test email failed: {str(e)}'))
            logger.error('Test email failed: %s', str(e))

    def _check_rate_limits(self, campaign):
        """Check all rate limits for the campaign"""
        from apps.email_engine.throttler import Throttler

        # Per-campaign rate limits
        hourly = Throttler.get_remaining_hour(campaign)
        daily = Throttler.get_remaining_day(campaign)
        minute = Throttler.get_remaining_minute(campaign)

        if hourly <= 0:
            logger.warning('Hourly limit reached for campaign %s', campaign.name)
            return False
        if daily <= 0:
            logger.warning('Daily limit reached for campaign %s', campaign.name)
            return False
        if minute <= 0:
            logger.warning('Per-minute limit reached for campaign %s', campaign.name)
            return False

        return True

    def _finalize(self, campaign, total_sent, total_failed):
        """Finalize campaign - mark complete if all done, else log status"""
        from apps.campaigns.models import Campaign

        campaign.refresh_from_db()
        pending_count = CampaignLead.objects.filter(
            campaign=campaign,
            status__in=['pending', 'queued', 'failed']
        ).count()

        if pending_count == 0 and not campaign.is_paused:
            # All leads processed - mark complete
            Campaign.objects.filter(pk=campaign.pk).update(
                status='completed',
                completed_at=timezone.now(),
            )
            self.stdout.write(self.style.SUCCESS(
                f'\nCampaign "{campaign.name}" fully completed!\n'
                f'  Total sent: {campaign.sent_count}\n'
                f'  Total failed: {campaign.failed_count}'
            ))
        else:
            self.stdout.write(
                f'\nCampaign "{campaign.name}" progress saved.\n'
                f'  Sent: {campaign.sent_count}\n'
                f'  Failed: {campaign.failed_count}\n'
                f'  Remaining (pending/failed): {pending_count}\n'
                f'  Current document: {campaign.current_document_id}\n'
                f'  Status: {campaign.get_status_display()}'
            )