from fastapi import Depends, Header, HTTPException

from .services import accounts


def current_user(authorization: str | None = Header(default=None)) -> dict:
    token = (authorization or "").replace("Bearer ", "").strip()
    user = accounts.user_by_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="未登录或登录已过期")
    return user


def require_teacher(user: dict = Depends(current_user)) -> dict:
    if user.get("role") != "teacher":
        raise HTTPException(status_code=403, detail="该功能仅教师端可见")
    return user


def require_student(user: dict = Depends(current_user)) -> dict:
    if user.get("role") != "student":
        raise HTTPException(status_code=403, detail="该功能仅学生端可见")
    return user


def require_admin(user: dict = Depends(current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="该功能仅后台管理员可见")
    return user
