"""试卷/测评注册表：扫描 data 下的测评文件，供专业/班级选择。"""
from __future__ import annotations

import json
from pathlib import Path

from .. import config

DEFAULT_ID = "assess_soft1"
PATTERNS = ("assess_*.json",)


class ExamNotFound(Exception):
    """测评/班级不存在，由全局异常处理器转成 404。"""


def _exam_path(exam_id: str) -> Path:
    return config.DATA_DIR / f"{exam_id}.json"


def list_exams() -> list[dict]:
    seen: set[Path] = set()
    out = []
    for pat in PATTERNS:
        for p in sorted(config.DATA_DIR.glob(pat)):
            if p in seen:
                continue
            seen.add(p)
            raw = json.loads(p.read_text(encoding="utf-8"))
            out.append(
                {
                    "exam_id": p.stem,
                    "major_id": raw.get("major_id", "general"),
                    "school": raw.get("school", ""),
                    "grade": raw.get("grade", ""),
                    "class_name": raw.get("class_name", ""),
                    "subject": raw.get("subject", ""),
                    "exam_name": raw.get("exam_name", ""),
                    "exam_date": raw.get("exam_date", ""),
                    "full_score": raw.get("full_score"),
                    "students": [{"id": s["id"], "name": s["name"]} for s in raw.get("students", [])],
                }
            )
    return out


def exam_ids() -> list[str]:
    return [e["exam_id"] for e in list_exams()]


def resolve(exam_id: str | None) -> Path:
    eid = exam_id or DEFAULT_ID
    path = _exam_path(eid)
    if not path.exists():
        raise ExamNotFound(f"找不到测评/班级 {eid}，可用: {', '.join(exam_ids())}")
    return path


def read_raw(exam_id: str) -> dict:
    return json.loads(resolve(exam_id).read_text(encoding="utf-8"))


def save_raw(exam_id: str, raw: dict) -> None:
    _exam_path(exam_id).write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")


def delete_exam(exam_id: str) -> bool:
    path = _exam_path(exam_id)
    if path.exists():
        path.unlink()
        return True
    return False
