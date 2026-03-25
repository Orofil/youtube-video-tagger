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
    elif d.days == 0 and d.seconds < 3600:
        minutes, seconds = divmod(d.total_seconds(), 60)
        return f"{int(minutes)}:{int(seconds):02d}"
    else:
        return str(d)