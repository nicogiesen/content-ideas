"""Date parsing/normalization helpers shared across platform fetchers."""

from datetime import datetime, timedelta, timezone


def days_ago(n):
    """Return the UTC date `n` days before today as a YYYY-MM-DD string."""
    return (datetime.now(timezone.utc) - timedelta(days=n)).strftime("%Y-%m-%d")


def timestamp_to_date(ts):
    """Convert a unix timestamp (int/str) to a UTC YYYY-MM-DD string, or None."""
    if ts in (None, ""):
        return None
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d")
    except (ValueError, TypeError, OSError):
        return None


def parse_x_date(created_at):
    """Parse an X/Twitter `created_at` string to YYYY-MM-DD, or None.

    Format example: 'Wed Mar 20 12:34:56 +0000 2026'
    """
    if not created_at:
        return None
    try:
        dt = datetime.strptime(created_at, "%a %b %d %H:%M:%S %z %Y")
        return dt.strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        return None


def parse_iso_date(value):
    """Parse an ISO 8601 datetime string to YYYY-MM-DD, or None.

    Format example: '2026-06-21T14:35:59.000+00:00' (a trailing 'Z' works too).
    """
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        return None
