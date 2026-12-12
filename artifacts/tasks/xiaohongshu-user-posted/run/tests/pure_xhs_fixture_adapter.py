"""Deterministic hash projection used by web-reverse verify-algo.py."""

from __future__ import annotations

import hashlib
import pathlib
import sys


RUN_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(RUN_DIR) not in sys.path:
    sys.path.insert(0, str(RUN_DIR))

from pure_xhs_sign import generate as generate_full  # noqa: E402


def _sha256(value: str | None) -> str | None:
    return hashlib.sha256(value.encode("utf-8")).hexdigest() if value else None


def generate(context: dict, pinned: dict | None = None) -> dict:
    result = generate_full(context, pinned)
    return {
        "x3_sha256": _sha256(result["x3"]),
        "x_s_sha256": _sha256(result["x_s"]),
        "x_s_common_sha256": _sha256(result["x_s_common"])
    }
