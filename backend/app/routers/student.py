import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..llm import prompts
from ..llm.client import llm
from ..security import require_student
from ..services.analyzer import analyze_class, analyze_student, load_scores
from ..services.catalog import get_major
from ..services.exams import resolve
from ..util import ndjson

router = APIRouter(prefix="/api/student", tags=["学生端"])

MEDIA = "application/x-ndjson"


class PlanReq(BaseModel):
    focus: str = ""


def _profile(user: dict) -> dict:
    assessment_id = user.get("assessment_id")
    student_id = user.get("student_id")
    if not assessment_id or not student_id:
        raise HTTPException(status_code=400, detail="该账号未绑定学生数据")
    data = load_scores(resolve(assessment_id))
    me = analyze_student(data, student_id)
    if me is None:
        raise HTTPException(status_code=404, detail="未找到学生数据")
    cls = analyze_class(data)
    major = get_major(user.get("major_id") or "") or {}
    me["class_name"] = cls["class_name"]
    me["class_size"] = cls["student_count"]
    me["major_name"] = major.get("name", "")
    me["major_icon"] = major.get("icon", "🎓")
    me["courses"] = major.get("courses", [])
    return me


@router.get("/profile")
def profile(user: dict = Depends(require_student)):
    return _profile(user)


@router.get("/rank")
def rank(user: dict = Depends(require_student)):
    assessment_id = user.get("assessment_id")
    data = load_scores(resolve(assessment_id))
    cls = analyze_class(data)
    return {
        "class_name": cls["class_name"],
        "me": user.get("student_id"),
        "list": [
            {"rank": s["rank"], "name": s["name"], "percent": s["percent"], "tier": s["tier"], "id": s["id"]}
            for s in cls["students"]
        ],
    }


@router.post("/plan/stream")
def plan_stream(req: PlanReq, user: dict = Depends(require_student)):
    me = _profile(user)

    def gen():
        yield ndjson({"kind": "profile", "payload": me})
        user_msg = (
            f"学生：{me['name']}（{me.get('major_name','')}）\n"
            f"综合得分率：{me['percent']}%，班级名次 {me['rank']}/{me['class_size']}\n"
            f"智能标签：{'、'.join(me.get('tags', []))}\n"
            f"六维能力：{json.dumps(me.get('ability_rate', {}), ensure_ascii=False)}\n"
            f"知识点掌握度：{json.dumps(me.get('knowledge_rate', {}), ensure_ascii=False)}\n"
            f"学生额外诉求：{req.focus or '无'}\n\n"
            "请按你的角色要求生成个性化学习计划。"
        )
        for delta in llm.chat_stream(prompts.SYSTEM_STUDY_PLAN, user_msg, temperature=0.6):
            yield ndjson({"kind": "text", "delta": delta})
        yield ndjson({"kind": "done"})

    return StreamingResponse(gen(), media_type=MEDIA)


def _student_data(me: dict) -> str:
    return (
        f"学生：{me['name']}（{me.get('major_name','')} · {me.get('class_name','')}）\n"
        f"综合得分率：{me['percent']}%，班级名次 {me['rank']}/{me['class_size']}，分层：{me.get('tier','')}\n"
        f"智能标签：{'、'.join(me.get('tags', []))}\n"
        f"六维能力：{json.dumps(me.get('ability_rate', {}), ensure_ascii=False)}\n"
        f"知识点掌握度：{json.dumps(me.get('knowledge_rate', {}), ensure_ascii=False)}\n"
    )


@router.post("/analysis/stream")
def analysis_stream(user: dict = Depends(require_student)):
    me = _profile(user)

    def gen():
        yield ndjson({"kind": "profile", "payload": me})
        for delta in llm.chat_stream(prompts.SYSTEM_STUDENT_ANALYSIS, _student_data(me) + "\n请按你的角色要求给出专属学情分析。", temperature=0.6):
            yield ndjson({"kind": "text", "delta": delta})
        yield ndjson({"kind": "done"})

    return StreamingResponse(gen(), media_type=MEDIA)


@router.post("/skills/stream")
def skills_stream(user: dict = Depends(require_student)):
    me = _profile(user)

    def gen():
        yield ndjson({"kind": "profile", "payload": me})
        for delta in llm.chat_stream(prompts.SYSTEM_SKILL_ADVICE, _student_data(me) + "\n请按你的角色要求推荐技能提升路径。", temperature=0.6):
            yield ndjson({"kind": "text", "delta": delta})
        yield ndjson({"kind": "done"})

    return StreamingResponse(gen(), media_type=MEDIA)
