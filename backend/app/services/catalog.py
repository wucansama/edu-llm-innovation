"""专业目录（静态 majors.json + 运行时动态添加的专业）。"""
from __future__ import annotations

import json
from pathlib import Path

from .. import config
from . import store

CATALOG_FILE = config.DATA_DIR / "majors.json"


def _static_majors() -> list[dict]:
    if not CATALOG_FILE.exists():
        return []
    return json.loads(CATALOG_FILE.read_text(encoding="utf-8")).get("majors", [])


def list_majors() -> list[dict]:
    majors = list(_static_majors())
    seen = {m["major_id"] for m in majors}
    for m in store.custom_majors():
        if m.get("major_id") not in seen:
            majors.append(m)
            seen.add(m["major_id"])
    return majors


def get_major(major_id: str) -> dict | None:
    return next((m for m in list_majors() if m["major_id"] == major_id), None)
