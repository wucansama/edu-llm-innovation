import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..llm import prompts
from ..llm.client import llm
from ..security import require_teacher
from ..services.access import ensure_exam_access
from ..services.analyzer import analyze_class, load_scores
from ..services.catalog import get_major
from ..services.exams import DEFAULT_ID, resolve
from ..util import ndjson

router = APIRouter(prefix="/api/teacher", tags=["教师端"], dependencies=[Depends(require_teacher)])

MEDIA = "application/x-ndjson"


class ExamReq(BaseModel):
    exam_id: str = DEFAULT_ID


class QuizReq(BaseModel):
    major_id: str = "soft"
    course: str = ""
    knowledge_points: str = ""
    count: int = 5
    difficulty: str = "中等"
    qtypes: str = "选择题、简答题"


def _warnings(exam_id: str) -> dict:
    data = load_scores(resolve(exam_id))
    stats = analyze_class(data)
    items = []
    for s in stats["students"]:
        ab = s.get("ability_rate") or {}
        weak_ab = min(ab, key=ab.get) if ab else None
        min_ab = ab.get(weak_ab, 100) if weak_ab else 100
        reasons = []
        if s["percent"] < 60:
            reasons.append(f"总分得分率仅 {s['percent']}%")
        if min_ab < 50:
            reasons.append(f"能力短板「{weak_ab}」{min_ab}%")
        if s.get("unanswered"):
            reasons.append(f"漏答 {s['unanswered']} 题")
        if not reasons:
            continue
        level = "高风险" if (s["percent"] < 50 or min_ab < 45) else "中风险"
        items.append(
            {
                "student_id": s["id"],
                "name": s["name"],
                "rank": s["rank"],
                "percent": s["percent"],
                "tier": s["tier"],
                "weakest_ability": weak_ab,
                "weakest_ability_rate": min_ab,
                "reasons": reasons,
                "level": level,
            }
        )
    items.sort(key=lambda x: x["percent"])
    class_ab = stats.get("ability_mastery", [])
    return {
        "class_name": stats["class_name"],
        "avg": stats["avg"],
        "student_count": stats["student_count"],
        "high": [i for i in items if i["level"] == "高风险"],
        "mid": [i for i in items if i["level"] == "中风险"],
        "weak_abilities": class_ab[:3],
        "count": len(items),
    }


@router.get("/warnings")
def warnings(exam_id: str = DEFAULT_ID, user: dict = Depends(require_teacher)):
    ensure_exam_access(user, exam_id)
    return _warnings(exam_id)


@router.post("/warnings/stream")
def warnings_stream(req: ExamReq, user: dict = Depends(require_teacher)):
    ensure_exam_access(user, req.exam_id)

    def gen():
        payload = _warnings(req.exam_id)
        yield ndjson({"kind": "warnings", "payload": payload})
        user = (
            f"以下是本班教学预警名单（结构化数据）：\n"
            f"{json.dumps(payload, ensure_ascii=False, indent=2)}\n"
            "请按你的角色要求输出教学预警分析与干预建议。"
        )
        for delta in llm.chat_stream(prompts.SYSTEM_WARNING, user, temperature=0.4):
            yield ndjson({"kind": "text", "delta": delta})
        yield ndjson({"kind": "done"})

    return StreamingResponse(gen(), media_type=MEDIA)


@router.post("/quiz/stream")
def quiz_stream(req: QuizReq):
    major = get_major(req.major_id) or {"name": req.major_id, "courses": []}
    kp = req.knowledge_points or "、".join(major.get("courses", [])[:3])
    user = (
        f"专业：{major['name']}\n课程：{req.course or '（见知识点）'}\n"
        f"知识点：{kp}\n题量：{req.count} 题\n难度：{req.difficulty}\n题型：{req.qtypes}\n\n"
        "请按你的角色要求生成测验题。"
    )

    def gen():
        for delta in llm.chat_stream(prompts.SYSTEM_QUIZ, user, temperature=0.6):
            yield ndjson({"kind": "text", "delta": delta})
        yield ndjson({"kind": "done"})

    return StreamingResponse(gen(), media_type=MEDIA)


@router.get("/students")
def students(exam_id: str = DEFAULT_ID, user: dict = Depends(require_teacher)):
    ensure_exam_access(user, exam_id)
    data = load_scores(resolve(exam_id))
    stats = analyze_class(data)
    return {
        "class_name": stats["class_name"],
        "major_id": data.major_id,
        "students": stats["students"],
        "tier_dist": stats.get("tier_dist", {}),
        "ability_mastery": stats.get("ability_mastery", []),
    }


class Turn(BaseModel):
    role: str
    content: str


class AssistantReq(BaseModel):
    history: list[Turn] = []


class NoticeReq(BaseModel):
    topic: str
    points: str = ""
    tone: str = "正式"


@router.post("/assistant/stream")
def assistant_stream(req: AssistantReq):
    turns = [{"role": t.role, "content": t.content} for t in req.history]
    if not any(t["role"] == "user" for t in turns):
        turns.append({"role": "user", "content": "你好，请介绍你能帮我做什么。"})
    transcript = "\n".join(f"{'教师' if m['role']=='user' else '助手'}: {m['content']}" for m in turns[-8:])

    def gen():
        for delta in llm.chat_stream(prompts.SYSTEM_TEACHING_ASSISTANT, transcript, temperature=0.7):
            yield ndjson({"kind": "text", "delta": delta})
        yield ndjson({"kind": "done"})

    return StreamingResponse(gen(), media_type=MEDIA)


@router.post("/notice/stream")
def notice_stream(req: NoticeReq):
    user_msg = (
        f"通知主题：{req.topic}\n"
        f"需要包含的要点：{req.points or '（无，请合理补充）'}\n"
        f"语气：{req.tone}\n\n请按你的角色要求生成班级通知。"
    )

    def gen():
        for delta in llm.chat_stream(prompts.SYSTEM_NOTICE, user_msg, temperature=0.6):
            yield ndjson({"kind": "text", "delta": delta})
        yield ndjson({"kind": "done"})

    return StreamingResponse(gen(), media_type=MEDIA)
