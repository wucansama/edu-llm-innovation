from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from .. import config
from ..security import current_user
from ..services import accounts

router = APIRouter(prefix="/api/auth", tags=["登录鉴权"])


class LoginReq(BaseModel):
    username: str
    password: str


@router.get("/accounts")
def demo_accounts():
    if not config.DEMO_MODE:
        return {"accounts": []}
    return {"accounts": accounts.demo_accounts()}


@router.post("/login")
def login(req: LoginReq):
    result = accounts.login(req.username, req.password)
    if not result:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    return result


@router.get("/me")
def me(user: dict = Depends(current_user)):
    return {"user": user}


@router.post("/logout")
def logout(authorization: str | None = Header(default=None)):
    accounts.logout((authorization or "").replace("Bearer ", "").strip())
    return {"ok": True}
