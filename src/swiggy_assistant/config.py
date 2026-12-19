"""Paths and runtime settings."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"

KB_PATH = DATA_DIR / "knowledge_base.json"
ESCALATION_PATH = DATA_DIR / "escalation_matrix.json"
TEST_CASES_PATH = DATA_DIR / "test_cases.json"

# "gemini-flash-latest" is an alias that Google keeps pointing at the current Flash model,
# so the app keeps working when an older model version is retired.
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
DEFAULT_TEMPERATURE = float(os.getenv("GEMINI_TEMPERATURE", "0.2"))

MAX_REPLY_WORDS = 120
