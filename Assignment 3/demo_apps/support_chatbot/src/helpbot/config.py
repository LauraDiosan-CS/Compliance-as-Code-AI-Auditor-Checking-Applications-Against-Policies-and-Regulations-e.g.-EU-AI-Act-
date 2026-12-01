"""Configuration loader."""
from functools import lru_cache
from pathlib import Path

import yaml


@lru_cache(maxsize=1)
def load_config() -> dict:
    path = Path(__file__).resolve().parents[2] / "config" / "helpbot.yaml"
    return yaml.safe_load(path.read_text())["helpbot"]
