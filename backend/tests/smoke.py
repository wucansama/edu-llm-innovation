"""无服务器冒烟测试：验证统计引擎、知识库检索与路由层可正常工作。
运行：cd backend && python -m tests.smoke
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.analyzer import analyze_class, analyze_student, load_scores
from app.services.kb import kb

failures: list[str] = []


def check(name: str, cond: bool) -> None:
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        failures.append(name)


def main() -> int:
    data = load_scores()
    stats = analyze_class(data)
    check("班级统计: 知识点掌握度非空", bool(stats["knowledge_mastery"]))
    check("班级统计: 薄弱top3", len(stats["weak_top3"]) == 3)
    check("班级统计: 平均分在0~满分", 0 <= stats["avg"] <= data.full_score)
    check("班级统计: 学生数", len(stats["students"]) == len(data.students))

    stu = analyze_student(data, data.students[0].id)
    check("学生统计: 返回且有名次", stu is not None and stu["rank"] is not None)

    hits = kb.retrieve("函数的单调性 定义证明")
    check(f"知识库检索命中({len(hits)})", len(hits) >= 1 and "单调性" in hits[0].text)

    import app.main  # noqa: F401  确认 FastAPI 应用可导入
    check("FastAPI 应用导入", True)

    print("-" * 40)
    if failures:
        print(f"共 {len(failures)} 项失败: {failures}")
        return 1
    print("全部通过。下一步: uvicorn app.main:app --port 8000 后打开 http://127.0.0.1:8000")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
