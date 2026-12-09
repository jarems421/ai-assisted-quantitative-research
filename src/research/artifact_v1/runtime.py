"""Subprocess-free runtime labels for reproducible artifact metadata."""
import os
import sys


def platform_label():
    """Return a stable OS label without invoking uname through subprocess."""
    if hasattr(os, "uname"):
        value = os.uname()
        return f"{value.sysname}-{value.release}-{value.machine}"
    return sys.platform
