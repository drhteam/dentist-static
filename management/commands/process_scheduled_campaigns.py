import logging
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Q

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Process campaigns that are scheduled to run now"

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show which campaigns would be processed without starting them'
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        from apps.campaigns.models import Campaign

        now = timezone.now()

        # Find campaigns that are scheduled and past their scheduled time
        scheduled_campaigns = Campaign.objects.filter(
            status='scheduled',
            scheduled_at__lte=now,
        )

        total = scheduled_campaigns.count()
        self.stdout.write(f'Found {total} scheduled campaign(s) ready to process.')

        if total == 0:
            return

        for campaign in scheduled_campaigns:
            self.stdout.write(
                f'  - Campaign #{campaign.pk}: "{campaign.name}" '
                f'(scheduled: {campaign.scheduled_at})'
            )

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f'Dry run: {total} campaign(s) would be started (skipped)'
                )
            )
            return

        # Process each campaign
        started = 0
        for campaign in scheduled_campaigns:
            try:
                campaign.status = 'running'
                campaign.started_at = now
                campaign.save(update_fields=['status', 'started_at', 'updated_at'])

                self.stdout.write(
                    self.style.SUCCESS(
                        f'Started campaign #{campaign.pk}: "{campaign.name}"'
                    )
                )
                started += 1

            except Exception as e:
                self.stderr.write(
                    self.style.ERROR(
                        f'Failed to start campaign #{campaign.pk}: '
                        f'"{campaign.name}": {str(e)}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Processed {started}/{total} scheduled campaign(s). '
                f'Run `python manage.py send_campaign <id>` for each '
                f'to actually send the emails.'
            )
        )