import logging
from datetime import timedelta
from django.utils import timezone

logger = logging.getLogger(__name__)


class WarmupManager:
    """
    Manages IP/Domain warming schedules for new sending infrastructure.
    Gradually increases daily send limits to establish sender reputation.
    """

    # Default warming schedule (emails per day per phase)
    WARMUP_SCHEDULE = [
        (1, 50),      # Day 1-2: 50/day
        (3, 100),     # Day 3-4: 100/day
        (5, 200),     # Day 5-6: 200/day
        (7, 350),     # Day 7-8: 350/day
        (9, 500),     # Day 9-10: 500/day
        (11, 750),    # Day 11-12: 750/day
        (13, 1000),   # Day 13+ : 1000/day
    ]

    def __init__(self):
        self.warmup_days = 14  # Total warmup period in days

    def get_daily_limit(self, campaign_start_date=None):
        """
        Get the maximum number of emails that can be sent today
        based on the warming schedule
        """
        if campaign_start_date is None:
            return self.get_max_daily_limit()

        days_running = (timezone.now() - campaign_start_date).days + 1
        daily_limit = self.WARMUP_SCHEDULE[0][1]  # Default to first tier

        for start_day, limit in self.WARMUP_SCHEDULE:
            if days_running >= start_day:
                daily_limit = limit

        return min(daily_limit, self.get_max_daily_limit())

    def get_max_daily_limit(self):
        """Get the maximum daily limit after warming is complete"""
        return self.WARMUP_SCHEDULE[-1][1]

    def get_remaining_for_today(self, campaign):
        """
        Get how many emails can still be sent today for a campaign
        """
        daily_limit = self.get_daily_limit(campaign.started_at)

        today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        sent_today = 0

        # Count sent today from EmailLog
        from apps.email_engine.models import EmailLog
        sent_today = EmailLog.objects.filter(
            campaign=campaign,
            status='sent',
            sent_at__gte=today_start,
        ).count()

        remaining = max(0, daily_limit - sent_today)
        return remaining

    def get_warming_progress(self, campaign):
        """
        Get detailed warming progress for display
        """
        if not campaign.started_at:
            return {
                'status': 'not_started',
                'days_running': 0,
                'current_limit': self.WARMUP_SCHEDULE[0][1],
                'max_limit': self.get_max_daily_limit(),
                'progress_percentage': 0,
                'days_remaining': self.warmup_days,
            }

        days_running = (timezone.now() - campaign.started_at).days + 1
        current_limit = self.get_daily_limit(campaign.started_at)
        max_limit = self.get_max_daily_limit()
        progress = min(100, int((days_running / self.warmup_days) * 100))
        days_remaining = max(0, self.warmup_days - days_running)

        return {
            'status': 'warming' if days_running <= self.warmup_days else 'completed',
            'days_running': days_running,
            'current_limit': current_limit,
            'max_limit': max_limit,
            'progress_percentage': progress,
            'days_remaining': days_remaining,
        }

    def should_warmup(self, campaign):
        """
        Determine if warming limits should still be applied
        """
        if not campaign.started_at:
            return True

        days_running = (timezone.now() - campaign.started_at).days
        return days_running < self.warmup_days

    def apply_limit_to_campaign(self, campaign, requested_count=1):
        """
        Check if sending N more emails today would exceed warming limits.
        Returns: (allowed: bool, remaining_today: int)
        """
        remaining = self.get_remaining_for_today(campaign)
        if requested_count <= remaining:
            return True, remaining
        return False, remaining