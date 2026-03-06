import os
import sys


def project_path(rel: str) -> str:
    """Resolve resources relative to the project root."""
    base = os.path.dirname(os.path.realpath(sys.argv[0]))
    return os.path.normpath(os.path.join(base, rel))