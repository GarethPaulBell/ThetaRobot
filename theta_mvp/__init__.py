"""Theta MVP package."""

from __future__ import annotations

import sys
from pathlib import Path


_REPO_ROOT = Path(__file__).resolve().parents[1]
_THETA_ROOT = _REPO_ROOT / "theta"
if _THETA_ROOT.exists():
    theta_path = str(_THETA_ROOT)
    if theta_path not in sys.path:
        sys.path.insert(0, theta_path)
