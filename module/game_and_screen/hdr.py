"""HDR display detection (Windows only; Linux returns no HDR information)."""

import sys

if sys.platform == "win32":
    from .hdr_windows import HdrDisplayInfo, enumerate_hdr_displays, get_monitor_hdr_info

    __all__ = ["HdrDisplayInfo", "enumerate_hdr_displays", "get_monitor_hdr_info"]
else:

    def enumerate_hdr_displays():
        return []

    def get_monitor_hdr_info(hmonitor):
        return None

    __all__ = ["enumerate_hdr_displays", "get_monitor_hdr_info"]
