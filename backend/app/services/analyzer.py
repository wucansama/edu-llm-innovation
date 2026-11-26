"""确定性学情统计引擎。

与 LLM 生成解耦：这里的每个数字都来自原始数据（可复现、可解释、可溯源），
LLM 只负责基于这些结构化统计做「解读与建议」，这正是本项目「循证」的体现。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Optional

from .. import config


@dataclass
class Question:
    id: str
    knowledge_point: str
    chapter: str
    qtype: str
    score: float
    full_score: float
    ability: Optional[str] = None


@dataclass
class StudentAnswer:
    id: str
    name: str
    scores: dict[str, Optional[float]]


@dataclass
class ExamData:
    school: str
    class_name: str
    subject: str
    exam_name: str
    full_score: float
    major_id: str = ""
    questions: list[Question] = field(default_factory=list)
    students: list[StudentAnswer] = field(default_factory=list)


def load_scores(path=None) -> ExamData:
    path = path or config.SCORES_FILE
    raw = json.loads(path.read_text(encoding="utf-8"))
    return ExamData(
        school=raw["school"],
        class_name=raw["class_name"],
        subject=raw["subject"],
        exam_name=raw["exam_name"],
        full_score=float(raw["full_score"]),
        major_id=raw.get("major_id", ""),
        questions=[Question(**q) for q in raw["questions"]],
        students=[StudentAnswer(**s) for s in raw["students"]],
    )


def _percent_of(kp_scores: list[tuple[Optional[float], float]]) -> float:
    total = sum(full for _, full in kp_scores)
    got = sum(score or 0.0 for score, _ in kp_scores if score is not None)
    return round(got / total * 100, 1) if total else 0.0


def _student_stats(stu: StudentAnswer, data: ExamData) -> dict:
    qmap = {q.id: q for q in data.questions}
    total = sum(s or 0.0 for s in stu.scores.values())
    unanswered = sum(1 for s in stu.scores.values() if s is None)
    kp_got: dict[str, list[tuple[Optional[float], float]]] = {}
    ab_got: dict[str, list[tuple[Optional[float], float]]] = {}
    for qid, score in stu.scores.items():
        q = qmap.get(qid)
        if not q:
            continue
        kp_got.setdefault(q.knowledge_point, []).append((score, q.full_score))
        if q.ability:
            ab_got.setdefault(q.ability, []).append((score, q.full_score))
    kp_rate = {kp: _percent_of(pairs) for kp, pairs in kp_got.items()}
    ability_rate = {ab: _percent_of(pairs) for ab, pairs in ab_got.items()}
    weakest = min(kp_rate, key=kp_rate.get) if kp_rate else None
    strongest = max(kp_rate, key=kp_rate.get) if kp_rate else None
    info = {
        "id": stu.id,
        "name": stu.name,
        "total": round(total, 1),
        "percent": round(total / data.full_score * 100, 1) if data.full_score else 0.0,
        "unanswered": unanswered,
        "knowledge_rate": kp_rate,
        "ability_rate": ability_rate,
        "weakest": weakest,
        "strongest": strongest,
    }
    info["tags"] = compute_tags(info)
    info["tier"] = tier_of(info["percent"])
    return info


def ability_dimensions(data: ExamData) -> list[str]:
    dims: list[str] = []
    for q in data.questions:
        if q.ability and q.ability not in dims:
            dims.append(q.ability)
    return dims


def tier_of(percent: float) -> str:
    if percent >= 85:
        return "拔尖层"
    if percent >= 70:
        return "优秀层"
    if percent >= 60:
        return "中坚层"
    if percent >= 50:
        return "临界层"
    return "待提高层"


def compute_tags(info: dict) -> list[str]:
    tags: list[str] = []
    p = info.get("percent", 0)
    if p >= 85:
        tags.append("拔尖")
    elif p >= 70:
        tags.append("优秀")
    elif p >= 60:
        tags.append("中坚")
    elif p >= 50:
        tags.append("临界")
    else:
        tags.append("待提高")
    if info.get("unanswered"):
        tags.append(f"漏答{info['unanswered']}题")
    if info.get("weakest"):
        tags.append(f"弱项:{info['weakest']}")
    if info.get("strongest") and info.get("strongest") != info.get("weakest"):
        tags.append(f"强项:{info['strongest']}")
    ar = info.get("ability_rate") or {}
    if ar:
        low = min(ar, key=ar.get)
        high = max(ar, key=ar.get)
        if ar[low] <= 55:
            tags.append(f"能力短板:{low}")
        else:
            tags.append("六维发展均衡")
        if ar[high] >= 85:
            tags.append(f"能力亮点:{high}")
    return tags[:6]


def summarize_stats(data: ExamData, stats: dict) -> dict:
    return {
        "school": data.school,
        "class_name": data.class_name,
        "subject": data.subject,
        "exam_name": data.exam_name,
        "full_score": data.full_score,
        "question_count": len(data.questions),
        "student_count": len(data.students),
        **stats,
    }


def analyze_class(data: ExamData) -> dict:
    stus = [_student_stats(s, data) for s in data.students]
    totals = [s["total"] for s in stus]
    avg = sum(totals) / len(totals) if totals else 0.0
    pass_line = data.full_score * 0.6
    good_line = data.full_score * 0.85
    n = len(stus) or 1
    buckets = {"<60%": 0, "60-69%": 0, "70-84%": 0, "85-100%": 0}
    for s in stus:
        p = s["percent"]
        if p < 60:
            buckets["<60%"] += 1
        elif p < 70:
            buckets["60-69%"] += 1
        elif p < 85:
            buckets["70-84%"] += 1
        else:
            buckets["85-100%"] += 1

    kp_got: dict[str, list[tuple[Optional[float], float]]] = {}
    qmap = {q.id: q for q in data.questions}
    for stu in data.students:
        for qid, score in stu.scores.items():
            q = qmap.get(qid)
            if not q:
                continue
            kp_got.setdefault(q.knowledge_point, []).append((score, q.full_score))
    knowledge = [
        {"name": kp, "mastery": _percent_of(pairs), "question_count": len(pairs)}
        for kp, pairs in kp_got.items()
    ]
    knowledge.sort(key=lambda x: x["mastery"])

    ab_got: dict[str, list[tuple[Optional[float], float]]] = {}
    for stu in data.students:
        for qid, score in stu.scores.items():
            q = qmap.get(qid)
            if not q or not q.ability:
                continue
            ab_got.setdefault(q.ability, []).append((score, q.full_score))
    ability_mastery = [
        {"name": ab, "mastery": _percent_of(pairs), "question_count": len(pairs)}
        for ab, pairs in ab_got.items()
    ]
    ability_mastery.sort(key=lambda x: x["mastery"], reverse=True)

    tier_dist: dict[str, int] = {}
    for s in stus:
        t = s["tier"]
        tier_dist[t] = tier_dist.get(t, 0) + 1

    ranked = sorted(stus, key=lambda x: -x["total"])
    for idx, s in enumerate(ranked, start=1):
        s["rank"] = idx

    stats = {
        "avg": round(avg, 1),
        "pass_rate": round(sum(1 for t in totals if t >= pass_line) / n * 100, 1),
        "good_rate": round(sum(1 for t in totals if t >= good_line) / n * 100, 1),
        "max": round(max(totals), 1) if totals else 0.0,
        "min": round(min(totals), 1) if totals else 0.0,
        "buckets": buckets,
        "knowledge_mastery": knowledge,
        "ability_dims": ability_dimensions(data),
        "ability_mastery": ability_mastery,
        "tier_dist": tier_dist,
        "weak_top3": [k["name"] for k in knowledge[:3]],
        "students": ranked,
    }
    return summarize_stats(data, stats)


def analyze_student(data: ExamData, student_id: str) -> Optional[dict]:
    stu = next((s for s in data.students if s.id == student_id), None)
    if stu is None:
        return None
    info = _student_stats(stu, data)
    info["ability_dims"] = ability_dimensions(data)
    info["rank"] = None
    base = analyze_class(data)
    all_ranked = {s["id"]: s["rank"] for s in base["students"]}
    info["rank"] = all_ranked.get(stu.id)
    return summarize_stats(data, info)
