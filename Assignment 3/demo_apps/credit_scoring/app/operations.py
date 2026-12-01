"""Operational controls used by the credit operations team."""
import os

SUSPEND_FILE = "/var/run/creditpilot/suspend"


def automated_scoring_suspended() -> bool:
    """Operations can suspend automated scoring at any moment by setting CREDITPILOT_MAINTENANCE=1 or by creating
    the suspend file; every new application is then routed to manual underwriting. No redeploy is needed."""
    return os.environ.get("CREDITPILOT_MAINTENANCE") == "1" or os.path.exists(SUSPEND_FILE)
