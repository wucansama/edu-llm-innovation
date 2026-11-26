"""演示账号、令牌与动态教师管理（原型用，非生产级安全）。"""
from __future__ import annotations

import secrets
import time

from . import store

# 内置账号（不可删除的 admin + 演示教师与学生）
USERS: dict[str, dict] = {
    "admin": {
        "password": "123456",
        "role": "admin",
        "name": "系统管理员",
        "title": "教务后台",
    },
    "teacher": {
        "password": "123456",
        "role": "teacher",
        "name": "王慧敏 老师",
        "title": "软件技术专业带头人",
        "major_id": "soft",
    },
    "teacher_ai": {
        "password": "123456",
        "role": "teacher",
        "name": "李国强 老师",
        "title": "人工智能专业教师",
        "major_id": "ai",
    },
    "teacher_mech": {
        "password": "123456",
        "role": "teacher",
        "name": "张伟 老师",
        "title": "机电一体化专业教师",
        "major_id": "mech",
    },
    "counselor": {
        "password": "123456",
        "role": "teacher",
        "name": "陈静 老师",
        "title": "专职辅导员",
        "major_id": "",
    },
    "student": {
        "password": "123456",
        "role": "student",
        "name": "杨雨",
        "major_id": "soft",
        "assessment_id": "assess_soft1",
        "student_id": "s1",
        "alias_only": True,
    },
    "soft": {
        "password": "123456",
        "role": "student",
        "name": "杨雨",
        "major_id": "soft",
        "assessment_id": "assess_soft1",
        "student_id": "s1",
    },
    "ai": {
        "password": "123456",
        "role": "student",
        "name": "李思颖",
        "major_id": "ai",
        "assessment_id": "assess_ai1",
        "student_id": "s1",
    },
    "mech": {
        "password": "123456",
        "role": "student",
        "name": "周子昂",
        "major_id": "mech",
        "assessment_id": "assess_mech1",
        "student_id": "s1",
    },
}

TOKENS: dict[str, tuple[str, float]] = {}
TOKEN_TTL = 12 * 3600  # 演示 token 12 小时过期；正式部署可换签名 JWT


def _dynamic_teachers() -> dict[str, dict]:
    hidden = set(store.hidden_teachers())
    out = {}
    for t in store.teachers():
        if t["username"] in hidden:
            continue
        out[t["username"]] = {**t, "role": "teacher", "custom": True}
    return out


def all_users() -> dict[str, dict]:
    hidden = set(store.hidden_teachers())
    merged = {u: v for u, v in USERS.items() if u not in hidden}
    merged.update(_dynamic_teachers())
    return merged


def login(username: str, password: str) -> dict | None:
    uname = (username or "").strip().lower()
    u = all_users().get(uname)
    if not u or u.get("password") != password:
        return None
    now = time.time()
    for token, (_, created) in list(TOKENS.items()):
        if now - created > TOKEN_TTL:
            TOKENS.pop(token, None)
    token = secrets.token_hex(16)
    TOKENS[token] = (uname, now)
    return {"token": token, "user": public_user(uname)}


def public_user(username: str) -> dict:
    u = all_users().get(username, {})
    return {
        "username": username,
        "role": u.get("role"),
        "name": u.get("name"),
        "title": u.get("title"),
        "major_id": u.get("major_id"),
        "assessment_id": u.get("assessment_id"),
        "student_id": u.get("student_id"),
        "custom": bool(u.get("custom")),
    }


def user_by_token(token: str | None) -> dict | None:
    entry = TOKENS.get(token or "")
    if not entry:
        return None
    username, created = entry
    if time.time() - created > TOKEN_TTL:
        TOKENS.pop(token or "", None)
        return None
    return public_user(username)


def logout(token: str | None) -> None:
    TOKENS.pop(token or "", None)


def list_teachers() -> list[dict]:
    out = []
    for uname, u in all_users().items():
        if u.get("role") == "teacher":
            out.append({
                "username": uname,
                "name": u.get("name"),
                "title": u.get("title"),
                "major_id": u.get("major_id", ""),
                "custom": bool(u.get("custom")),
            })
    return out


def demo_accounts() -> list[dict]:
    base_pw = {"username_raw": None}
    accounts = []
    for uname, u in all_users().items():
        if u.get("alias_only"):
            continue
        if u.get("role") == "admin":
            label = f"后台端（{u.get('name')}）"
        elif u.get("role") == "teacher":
            label = f"教师端（{u.get('name')} · {u.get('title','')}）"
        else:
            label = f"学生端（{u.get('name')}）"
        accounts.append({"username": uname, "password": u.get("password", ""), "label": label, "role": u.get("role")})
    order = {"admin": 0, "teacher": 1, "student": 2}
    accounts.sort(key=lambda a: (order.get(a["role"], 9), a["username"]))
    return accounts
