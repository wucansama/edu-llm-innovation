from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..llm import prompts
from ..llm.client import llm
from ..security import current_user, require_teacher
from ..services.access import ensure_exam_access
from ..services.analyzer import analyze_class, load_scores
from ..services.exams import DEFAULT_ID, resolve
from ..services.kb import kb
from ..util import ndjson

router = APIRouter(prefix="/api/lesson", tags=["智能备课"], dependencies=[Depends(require_teacher)])

MEDIA = "application/x-ndjson"


class LessonReq(BaseModel):
    exam_id: str = DEFAULT_ID
    subject: str = "数学"
    chapter: str = "函数的单调性"
    include_learning: bool = True
    lesson_minutes: int = 45


def _build_prompt(req: LessonReq) -> str:
    hits = kb.retrieve(req.chapter)
    kb_text = "\n\n".join(c.text for c in hits)
    user = (
        f"学科：{req.subject}\n要备课的章节：{req.chapter}\n建议课时：{req.lesson_minutes}分钟\n\n"
        f"===== 课标/教材知识库检索片段（引用依据）=====\n{kb_text}\n"
    )
    if req.include_learning:
        try:
            stats = analyze_class(load_scores(resolve(req.exam_id)))
            weak = "、".join(stats["weak_top3"])
            mastery = {k["name"]: f"{k['mastery']}%" for k in stats["knowledge_mastery"]}
            user += (
                f"\n===== {stats['class_name']} 学情摘要（用于因材施教）=====\n"
                f"平均分 {stats['avg']}，薄弱知识点：{weak}。知识点掌握度：{mastery}\n"
                f"请据此把教学重难点与分层练习与该班薄弱点对齐。\n"
            )
        except Exception as e:
            user += f"\n(学情数据暂不可用：{e})\n"
    return user


@router.post("/plan/stream")
def plan_stream(req: LessonReq, user: dict = Depends(current_user)):
    ensure_exam_access(user, req.exam_id)

    def gen():
        for delta in llm.chat_stream(prompts.SYSTEM_LESSON_PLAN, _build_prompt(req), temperature=0.5):
            yield ndjson({"kind": "text", "delta": delta})
        yield ndjson({"kind": "done"})

    return StreamingResponse(gen(), media_type=MEDIA)


@router.post("/plan")
def plan_blocking(req: LessonReq, user: dict = Depends(current_user)):
    ensure_exam_access(user, req.exam_id)
    return {"ai": llm.chat(prompts.SYSTEM_LESSON_PLAN, _build_prompt(req), temperature=0.5)}
