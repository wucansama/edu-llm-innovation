from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..llm import prompts
from ..llm.client import llm
from ..security import current_user
from ..util import ndjson

router = APIRouter(prefix="/api/tutor", tags=["个性化辅导"], dependencies=[Depends(current_user)])

MEDIA = "application/x-ndjson"


class Turn(BaseModel):
    role: str
    content: str


class TutorReq(BaseModel):
    subject: str = "数学"
    history: list[Turn] = []


def _transcript(req: TutorReq) -> str:
    turns = [{"role": t.role, "content": t.content} for t in req.history]
    if not any(t["role"] == "user" for t in turns):
        turns.append({"role": "user", "content": "我准备好开始学习了。"})
    return "\n".join(f"{'学生' if m['role']=='user' else '老师'}: {m['content']}" for m in turns[-8:])


@router.post("/chat/stream")
def chat_stream(req: TutorReq):
    def gen():
        for delta in llm.chat_stream(prompts.tutor_system(req.subject), _transcript(req), temperature=0.7):
            yield ndjson({"kind": "text", "delta": delta})
        yield ndjson({"kind": "done"})

    return StreamingResponse(gen(), media_type=MEDIA)


@router.post("/chat")
def chat_blocking(req: TutorReq):
    return {"ai": llm.chat(prompts.tutor_system(req.subject), _transcript(req), temperature=0.7)}
