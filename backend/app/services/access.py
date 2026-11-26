"""资源级访问控制。

`security.py` 只负责“角色”，这里再负责“这条数据是不是你的”：
- 管理员：全部
- 教师：本人所属专业；未绑定专业（如辅导员）可看全部
- 学生：仅本人绑定的测评/班级
"""
from __future__ import annotations

from fastapi import HTTPException

from .exams import read_raw


def ensure_exam_access(user: dict, exam_id: str) -> dict:
    role = user.get("role")
    if role == "admin":
        return read_raw(exam_id)
    if role == "student":
        if exam_id != user.get("assessment_id"):
            raise HTTPException(status_code=403, detail="无权访问其他班级的数据")
        return read_raw(exam_id)
    if role == "teacher":
        raw = read_raw(exam_id)
        major = user.get("major_id") or ""
        if major and raw.get("major_id") != major:
            raise HTTPException(status_code=403, detail="无权访问其他专业的数据")
        return raw
    raise HTTPException(status_code=403, detail="无权访问")


def filter_exams(user: dict, exams: list[dict]) -> list[dict]:
    role = user.get("role")
    if role == "admin":
        return exams
    if role == "student":
        return [e for e in exams if e.get("exam_id") == user.get("assessment_id")]
    if role == "teacher" and user.get("major_id"):
        return [e for e in exams if e.get("major_id") == user.get("major_id")]
    return exams
