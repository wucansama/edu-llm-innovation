import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..llm import prompts
from ..llm.client import llm
from ..security import current_user
from ..services.access import ensure_exam_access, filter_exams
from ..services.analyzer import analyze_class, analyze_student, load_scores
from ..services.exams import DEFAULT_ID, list_exams, resolve
from ..util import ndjson

router = APIRouter(prefix="/api/learning", tags=["学情诊断"], dependencies=[Depends(current_user)])

MEDIA = "application/x-ndjson"


class ExamReq(BaseModel):
    exam_id: str = DEFAULT_ID


class StudentReq(BaseModel):
    exam_id: str = DEFAULT_ID
    student_id: str = "s1"


def _load(exam_id: str):
    return load_scores(resolve(exam_id))


def _ai_user(stats: dict) -> str:
    return f"以下是学情统计数据：\n{json.dumps(stats, ensure_ascii=False, indent=2)}\n请按你的角色要求输出学情分析报告。"


def _text_events(system: str, user: str, temperature: float = 0.4):
    for delta in llm.chat_stream(system, user, temperature=temperature):
        yield ndjson({"kind": "text", "delta": delta})
    yield ndjson({"kind": "done"})


@router.get("/overview")
def overview(user: dict = Depends(current_user)):
    return {
        "exams": filter_exams(user, list_exams()),
        "default_exam_id": DEFAULT_ID,
        "model": llm.model_label,
        "provider": llm.provider,
    }


@router.post("/class/stream")
def class_stream(req: ExamReq, user: dict = Depends(current_user)):
    ensure_exam_access(user, req.exam_id)

    def gen():
        data = _load(req.exam_id)
        stats = analyze_class(data)
        yield ndjson({"kind": "stats", "payload": stats})
        yield from _text_events(prompts.SYSTEM_LEARNING_ANALYSIS, _ai_user(stats))

    return StreamingResponse(gen(), media_type=MEDIA)


@router.post("/student/stream")
def student_stream(req: StudentReq, user: dict = Depends(current_user)):
    # 学生只能看自己；教师/管理员可看本范围内的任意学生
    student_id = user["student_id"] if user.get("role") == "student" and user.get("student_id") else req.student_id
    ensure_exam_access(user, req.exam_id)

    def gen():
        data = _load(req.exam_id)
        stats = analyze_student(data, student_id)
        if stats is None:
            yield ndjson({"kind": "error", "message": f"未找到学生 {student_id}"})
            yield ndjson({"kind": "done"})
            return
        yield ndjson({"kind": "stats", "payload": stats})
        yield from _text_events(prompts.SYSTEM_LEARNING_ANALYSIS, _ai_user(stats))

    return StreamingResponse(gen(), media_type=MEDIA)


@router.api_route("/class", methods=["GET", "POST"])
def class_blocking(req: ExamReq | None = None, user: dict = Depends(current_user)):
    exam_id = req.exam_id if req is not None else DEFAULT_ID
    ensure_exam_access(user, exam_id)
    stats = analyze_class(_load(exam_id))
    return {"stats": stats, "ai": llm.chat(prompts.SYSTEM_LEARNING_ANALYSIS, _ai_user(stats), temperature=0.4)}


@router.post("/student")
def student_blocking(req: StudentReq, user: dict = Depends(current_user)):
    ensure_exam_access(user, req.exam_id)
    student_id = user["student_id"] if user.get("role") == "student" and user.get("student_id") else req.student_id
    stats = analyze_student(_load(req.exam_id), student_id)
    if stats is None:
        return {"error": f"未找到学生 {student_id}"}
    return {"stats": stats, "ai": llm.chat(prompts.SYSTEM_LEARNING_ANALYSIS, _ai_user(stats), temperature=0.4)}
