from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..security import current_user
from ..services import accounts, store
from ..services.access import ensure_exam_access
from ..services.exams import list_exams

router = APIRouter(prefix="/api/messages", tags=["师生留言与通知"])


class SendReq(BaseModel):
    content: str
    to: str = ""
    exam_id: str = ""


def _name_of(username: str) -> str:
    return accounts.all_users().get(username, {}).get("name", username)


def _contacts() -> dict:
    teachers, students = [], []
    for uname, u in accounts.all_users().items():
        if u.get("alias_only"):
            continue
        item = {"username": uname, "name": u.get("name"), "major_id": u.get("major_id"), "role": u.get("role")}
        (students if u.get("role") == "student" else teachers).append(item)
    return {"teachers": teachers, "students": students}


@router.get("/contacts")
def contacts(user: dict = Depends(current_user)):
    c = _contacts()
    if user["role"] == "student":
        return {"me": user, "teachers": c["teachers"], "students": []}
    return {"me": user, "teachers": c["teachers"], "students": c["students"]}


@router.post("/send")
def send(req: SendReq, user: dict = Depends(current_user)):
    content = (req.content or "").strip()
    if not content:
        raise HTTPException(status_code=400, detail="留言内容不能为空")
    if req.exam_id:
        if user["role"] != "teacher":
            raise HTTPException(status_code=403, detail="只有教师可以发布班级通知")
        ensure_exam_access(user, req.exam_id)
        cls = next((e for e in list_exams() if e["exam_id"] == req.exam_id), None)
        msg = {
            "from": user["username"], "from_name": user["name"], "role": user["role"],
            "to": "", "to_name": "", "scope": "class", "exam_id": req.exam_id,
            "class_name": (cls or {}).get("class_name", ""), "content": content,
        }
    else:
        to = req.to.strip() or ("teacher" if user["role"] == "student" else "")
        if not to:
            raise HTTPException(status_code=400, detail="请选择接收人")
        if to not in accounts.all_users():
            raise HTTPException(status_code=404, detail=f"找不到用户 {to}")
        msg = {
            "from": user["username"], "from_name": user["name"], "role": user["role"],
            "to": to, "to_name": _name_of(to), "scope": "direct",
            "exam_id": "", "class_name": "", "content": content,
        }
    return store.add_message(msg)


def _visible(user: dict) -> list[dict]:
    me = user["username"]
    out = []
    for m in store.all_messages():
        if m.get("scope") == "class":
            if user["role"] == "teacher" or m.get("exam_id") == user.get("assessment_id"):
                out.append(m)
        elif me in (m.get("from"), m.get("to")):
            out.append(m)
    return out


@router.get("/inbox")
def inbox(user: dict = Depends(current_user)):
    msgs = sorted(_visible(user), key=lambda m: m.get("id", 0))
    return {"messages": msgs, "contacts": _contacts() if user["role"] == "teacher" else {"teachers": _contacts()["teachers"]}}


@router.get("/thread")
def thread(peer: str, user: dict = Depends(current_user)):
    me = user["username"]
    msgs = [m for m in store.all_messages()
            if m.get("scope") == "direct" and {m.get("from"), m.get("to")} == {me, peer}]
    return {"peer": peer, "peer_name": _name_of(peer), "messages": sorted(msgs, key=lambda m: m.get("id", 0))}
