"""按专业模板生成一个新班级的测评数据文件。"""
from __future__ import annotations

import json
import random
import time
import uuid

from .. import config

FULLS = [9, 8, 9, 8, 9, 8, 8, 9, 8, 8, 8, 8]


def _new_id(prefix: str) -> str:
    # 原实现用毫秒取模，约 2.8 小时一循环且同毫秒会撞；改用 uuid 前缀
    return f"{prefix}{uuid.uuid4().hex[:8]}"


def make_assessment(major: dict, class_name: str, grade: str, student_count: int = 8) -> str:
    dims = major.get("ability_dims") or ["能力一", "能力二", "能力三", "能力四", "能力五", "能力六"]
    courses = major.get("courses") or ["专业核心课"]
    exam_id = _new_id("assess_")
    questions = []
    for i in range(12):
        course = courses[min(i * len(courses) // 12, len(courses) - 1)]
        questions.append(
            {
                "id": f"q{i+1}",
                "knowledge_point": course,
                "chapter": course,
                "qtype": ["单选题", "填空题", "实操题"][i % 3],
                "score": FULLS[i],
                "full_score": FULLS[i],
                "ability": dims[i % len(dims)],
            }
        )
    rng = random.Random(exam_id)
    levels = sorted([rng.uniform(0.45, 0.95) for _ in range(student_count)], reverse=True)
    students = []
    for idx in range(student_count):
        base = levels[idx]
        scores = {}
        for q in questions:
            v = max(0.05, min(1.0, base + rng.gauss(0, 0.13)))
            scores[q["id"]] = min(q["full_score"], round(q["full_score"] * v))
        students.append({"id": f"s{idx+1}", "name": f"学生{idx+1:02d}", "scores": scores})
    exam = {
        "major_id": major["major_id"],
        "school": major.get("school", "武汉江夏职业技术学院"),
        "grade": grade,
        "class_name": class_name,
        "subject": "专业综合能力测评",
        "exam_name": "2025-2026学年专业技能测评",
        "exam_date": time.strftime("%Y-%m-%d"),
        "full_score": 100,
        "questions": questions,
        "students": students,
    }
    (config.DATA_DIR / f"{exam_id}.json").write_text(
        json.dumps(exam, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return exam_id
