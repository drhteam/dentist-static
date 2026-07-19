import time
import threading
import logging

logger = logging.getLogger(__name__)


class Throttler:
    """Rate limiting for email sends to avoid hitting provider limits"""

    # Default limits (per second / per hour)
    DEFAULT_PER_SECOND = 5
    DEFAULT_PER_HOUR = 500
    DEFAULT_PER_DAY = 10000

    def __init__(self, per_second=None, per_hour=None, per_day=None):
        self.per_second = per_second or self.DEFAULT_PER_SECOND
        self.per_hour = per_hour or self.DEFAULT_PER_HOUR
        self.per_day = per_day or self.DEFAULT_PER_DAY

        self._lock = threading.Lock()
        self._second_timestamps = []
        self._hour_count = 0
        self._hour_reset = time.time() + 3600
        self._day_count = 0
        self._day_reset = time.time() + 86400

    def can_send(self):
        """Check if we can send an email within rate limits"""
        with self._lock:
            now = time.time()

            # Reset counters if time period has passed
            self._maybe_reset(now)

            # Check per-second limit
            self._second_timestamps = [
                ts for ts in self._second_timestamps
                if now - ts < 1.0
            ]
            if len(self._second_timestamps) >= self.per_second:
                return False

            # Check per-hour limit
            if self._hour_count >= self.per_hour:
                return False

            # Check per-day limit
            if self._day_count >= self.per_day:
                return False

            return True

    def record_send(self):
        """Record that an email was sent"""
        with self._lock:
            now = time.time()
            self._maybe_reset(now)
            self._second_timestamps.append(now)
            self._hour_count += 1
            self._day_count += 1

    def get_remaining(self):
        """Get remaining sends for current period"""
        with self._lock:
            now = time.time()
            self._maybe_reset(now)

            # Clean old second timestamps
            self._second_timestamps = [
                ts for ts in self._second_timestamps
                if now - ts < 1.0
            ]

            return {
                'per_second': max(0, self.per_second - len(self._second_timestamps)),
                'per_hour': max(0, self.per_hour - self._hour_count),
                'per_day': max(0, self.per_day - self._day_count),
                'hour_reset_in': max(0, self._hour_reset - now),
                'day_reset_in': max(0, self._day_reset - now),
            }

    def _maybe_reset(self, now):
        """Reset counters if time period has passed"""
        if now >= self._hour_reset:
            self._hour_count = 0
            self._hour_reset = now + 3600

        if now >= self._day_reset:
            self._day_count = 0
            self._day_reset = now + 86400

    def set_limits(self, per_second=None, per_hour=None, per_day=None):
        """Dynamically update rate limits"""
        with self._lock:
            if per_second is not None:
                self.per_second = per_second
            if per_hour is not None:
                self.per_hour = per_hour
            if per_day is not None:
                self.per_day = per_day


# Module-level convenience functions
default_throttler = Throttler()


def can_send():
    """Check if we can send within limits"""
    return default_throttler.can_send()


def record_send():
    """Record a sent email"""
    return default_throttler.record_send()