"""Shared import helpers for QA script unit tests."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

QA_DIR = Path(__file__).resolve().parent.parent
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

if str(QA_DIR) not in sys.path:
    sys.path.insert(0, str(QA_DIR))
# POV-255: shared host scripts (claude_cli, summary_writer) live one level up, in scripts/
SCRIPTS_DIR = QA_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def load_qa_script(module_name: str, filename: str) -> ModuleType:
    """Load a hyphenated Python script from scripts/qa/ by filename."""
    script_path = QA_DIR / filename
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module
