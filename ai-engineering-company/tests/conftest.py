import importlib.util
import json
from pathlib import Path

import pytest

SKILL_ROOT = Path(__file__).resolve().parents[1]
LIFECYCLE_PATH = SKILL_ROOT / "scripts" / "lifecycle.py"
REGISTRY_PATH = SKILL_ROOT / "assets" / "registry.json"


def load_lifecycle_module():
    spec = importlib.util.spec_from_file_location("lifecycle", LIFECYCLE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def lifecycle_module():
    return load_lifecycle_module()


@pytest.fixture
def registry():
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


@pytest.fixture
def lc(lifecycle_module, tmp_path, registry):
    return lifecycle_module.Lifecycle(tmp_path, registry)