import os
from datetime import timedelta
import sys


def project_path(rel: str) -> str:
    """Resolve resources relative to the project root."""
    base = os.path.dirname(os.path.realpath(sys.argv[0]))
    return os.path.normpath(os.path.join(base, rel))


def simplify_number(n: int) -> str:
    try:
        if n >= 1_000_000_000:
            return f"{n/1_000_000_000:.1f}B"
        if n >= 1_000_000:
            return f"{n/1_000_000:.1f}M"
        if n >= 1_000:
            return f"{n/1_000:.1f}K"
        return str(n)
    except TypeError:
        return ""


def format_duration(d: timedelta) -> str:
    if not d:
        return ""

    hours, remainder = divmod(d.total_seconds(), 3600)
    minutes, seconds = divmod(remainder, 60)

    if hours:
        return f"{int(hours)}:{int(minutes):02d}:{int(seconds):02d}"
    return f"{int(minutes)}:{int(seconds):02d}"