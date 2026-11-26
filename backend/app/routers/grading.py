from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..llm import prompts
from ..llm.client import llm
from ..security import require_teacher
from ..util import ndjson

router = APIRouter(prefix="/api/grading", tags=["智慧批改"], dependencies=[Depends(require_teacher)])

MEDIA = "application/x-ndjson"

DEFAULT_RUBRIC = (
    "作文批改评分维度（满分100）：结构20 / 内容与立意40 / 语言表达30 / 卷面规范10。"
)


class GradingReq(BaseModel):
    subject: str = "语文"
    question: str
    answer: str
    rubric: str = DEFAULT_RUBRIC


def _build_prompt(req: GradingReq) -> str:
    return (
        f"学科：{req.subject}\n"
        f"===== 题目 =====\n{req.question}\n"
        f"===== 评分标准 =====\n{req.rubric}\n"
        f"===== 学生作答 =====\n{req.answer}\n\n"
        "请按你的角色要求完成批改。"
    )


@router.post("/essay/stream")
def grade_stream(req: GradingReq):
    def gen():
        for delta in llm.chat_stream(prompts.SYSTEM_GRADING, _build_prompt(req), temperature=0.3):
            yield ndjson({"kind": "text", "delta": delta})
        yield ndjson({"kind": "done"})

    return StreamingResponse(gen(), media_type=MEDIA)


@router.post("/essay")
def grade_blocking(req: GradingReq):
    return {"ai": llm.chat(prompts.SYSTEM_GRADING, _build_prompt(req), temperature=0.3)}
