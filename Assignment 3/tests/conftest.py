import shutil
from pathlib import Path

import pytest

from compliance_auditor.rules import find_opa

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo_apps"
POLICIES = ROOT / "policies"

requires_opa = pytest.mark.skipif(find_opa() is None, reason="OPA binary not available (compliance-auditor setup-opa)")


@pytest.fixture
def hr_app() -> Path:
    return DEMO / "hr_screening"


@pytest.fixture
def chatbot_app() -> Path:
    return DEMO / "support_chatbot"


@pytest.fixture
def app_copy(tmp_path, hr_app) -> Path:
    """A writable copy of the HR demo application."""
    target = tmp_path / "hr_screening"
    shutil.copytree(hr_app, target)
    return target
