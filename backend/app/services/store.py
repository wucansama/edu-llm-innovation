"""轻量 JSON 持久化：动态专业/班级、教师、师生留言、操作日志（原型用）。"""
from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
import time
from pathlib import Path

from .. import config

log = logging.getLogger(__name__)

STORE_FILE: Path = config.DATA_DIR / "runtime.json"
_lock = threading.Lock()
_EMPTY = {"majors": [], "messages": [], "teachers": [], "logs": [], "hidden_teachers": []}


def _load() -> dict:
    if not STORE_FILE.exists():
        return json.loads(json.dumps(_EMPTY))
    try:
        d = json.loads(STORE_FILE.read_text(encoding="utf-8"))
        for k in _EMPTY:
            d.setdefault(k, [])
        return d
    except Exception:
        log.exception("runtime.json 解析失败，已保留损坏文件并回退为空数据")
        try:
            STORE_FILE.replace(STORE_FILE.with_name(f"runtime.corrupt-{int(time.time())}.json"))
        except Exception:
            pass
        return json.loads(json.dumps(_EMPTY))


def _save(d: dict) -> None:
    """先写临时文件再原子替换，避免进程中断留下半截 JSON。"""
    payload = json.dumps(d, ensure_ascii=False, indent=2)
    fd, tmp = tempfile.mkstemp(prefix=".runtime-", suffix=".tmp", dir=str(STORE_FILE.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, STORE_FILE)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ---------------- 动态专业 ----------------
def custom_majors() -> list[dict]:
    with _lock:
        return _load()["majors"]


def add_major(major: dict) -> dict:
    with _lock:
        d = _load()
        d["majors"].append(major)
        _save(d)
    return major


def remove_major(major_id: str) -> bool:
    with _lock:
        d = _load()
        before = len(d["majors"])
        d["majors"] = [m for m in d["majors"] if m.get("major_id") != major_id]
        _save(d)
        return len(d["majors"]) < before


# ---------------- 动态教师 ----------------
def teachers() -> list[dict]:
    with _lock:
        return _load()["teachers"]


def add_teacher(teacher: dict) -> dict:
    with _lock:
        d = _load()
        d["teachers"].append(teacher)
        _save(d)
    return teacher


def update_teacher(username: str, patch: dict) -> bool:
    with _lock:
        d = _load()
        for t in d["teachers"]:
            if t["username"] == username:
                t.update(patch)
                _save(d)
                return True
    return False


def remove_teacher(username: str) -> bool:
    with _lock:
        d = _load()
        before = len(d["teachers"])
        d["teachers"] = [t for t in d["teachers"] if t["username"] != username]
        _save(d)
        return len(d["teachers"]) < before


def hidden_teachers() -> list[str]:
    with _lock:
        return _load()["hidden_teachers"]


def hide_teacher(username: str) -> None:
    with _lock:
        d = _load()
        if username not in d["hidden_teachers"]:
            d["hidden_teachers"].append(username)
        _save(d)


def unhide_teacher(username: str) -> None:
    with _lock:
        d = _load()
        d["hidden_teachers"] = [u for u in d["hidden_teachers"] if u != username]
        _save(d)


# ---------------- 留言/通知 ----------------
def add_message(msg: dict) -> dict:
    with _lock:
        d = _load()
        msg["id"] = max((m.get("id", 0) for m in d["messages"]), default=0) + 1
        msg["ts"] = time.strftime("%Y-%m-%d %H:%M")
        d["messages"].append(msg)
        _save(d)
    return msg


def all_messages() -> list[dict]:
    with _lock:
        return _load()["messages"]


# ---------------- 操作日志 ----------------
def add_log(actor: str, action: str, target: str = "") -> dict:
    with _lock:
        d = _load()
        entry = {
            "id": max((x.get("id", 0) for x in d["logs"]), default=0) + 1,
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "actor": actor,
            "action": action,
            "target": target,
        }
        d["logs"].append(entry)
        d["logs"] = d["logs"][-500:]
        _save(d)
    return entry


def logs() -> list[dict]:
    with _lock:
        return _load()["logs"]
