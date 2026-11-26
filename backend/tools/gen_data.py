"""生成专业目录与三个专业的技能测评样数据（可重复运行，结果确定）。
每个专业生成 2 个班级。
运行：cd backend && python tools/gen_data.py
"""
import json
import random
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "app" / "data"

MAJORS = [
    {
        "major_id": "soft",
        "name": "软件技术",
        "icon": "💻",
        "ability_dims": ["编程基础", "数据结构", "数据库应用", "前端开发", "后端开发", "工程素养"],
        "courses": ["程序设计基础", "数据结构", "数据库原理", "Web前端开发", "Java后端开发"],
        "class_name": "软件技术2024级1班",
        "grade": "2024级",
    },
    {
        "major_id": "ai",
        "name": "人工智能技术应用",
        "icon": "🤖",
        "ability_dims": ["数学基础", "Python编程", "机器学习", "深度学习", "数据处理", "模型工程"],
        "courses": ["Python程序设计", "数据分析与可视化", "机器学习基础", "深度学习入门", "计算机视觉"],
        "class_name": "人工智能2024级1班",
        "grade": "2024级",
    },
    {
        "major_id": "mech",
        "name": "机电一体化技术",
        "icon": "⚙️",
        "ability_dims": ["机械识图", "电气控制", "传感器技术", "PLC编程", "液压气动", "安全规范"],
        "courses": ["机械制图", "电气控制与PLC", "传感器与检测技术", "液压与气动", "机电设备维修"],
        "class_name": "机电2024级1班",
        "grade": "2024级",
    },
]

NAMES_1 = {
    "soft": ["杨雨", "李思颖", "王浩然", "赵一凡", "陈默", "周雨桐", "吴迪", "郑好"],
    "ai": ["刘星辰", "张雨桐", "黄俊杰", "苏晚晴", "唐子墨", "林诗涵", "罗一帆", "邓家豪"],
    "mech": ["周子昂", "许佳琪", "韩欣怡", "谢子渊", "冯思远", "曹语桐", "蒋明轩", "沈清越"],
}
NAMES_2 = {
    "soft": ["孙嘉懿", "何欣妍", "胡博文", "邹雅琪", "薛子豪", "程若曦", "龚俊熙", "白梦瑶"],
    "ai": ["顾言蹊", "毛梓萱", "阎浩宇", "段清和", "方泽楷", "邱语晨", "段书瑶", "尹昊然"],
    "mech": ["谭景行", "贺清欢", "殷启航", "龚静怡", "范志远", "柳依依", "戴子轩", "薛佳音"],
}
ABILITY_ORDER = [0.93, 0.78, 0.86, 0.57, 0.72, 0.64, 0.52, 0.90]
FULLS = [9, 8, 9, 8, 9, 8, 8, 9, 8, 8, 8, 8]


def make_exam(major: dict, class_name: str, names: list[str]) -> dict:
    mid = major["major_id"]
    courses = major["courses"]
    dims = major["ability_dims"]
    questions = []
    for i in range(12):
        course = courses[min(i * len(courses) // 12, len(courses) - 1)]
        questions.append(
            {
                "id": f"q{i+1}",
                "knowledge_point": course,
                "chapter": course,
                "qtype": ["单选题", "填空题", "实操题"][i % 3],
                "score": FULLS[i],
                "full_score": FULLS[i],
                "ability": dims[i % 6],
            }
        )
    students = []
    for idx, name in enumerate(names):
        rng = random.Random(f"{mid}|{class_name}|{name}")
        base = ABILITY_ORDER[idx % len(ABILITY_ORDER)]
        scores = {}
        for q in questions:
            v = max(0.08, min(1.0, base + rng.gauss(0, 0.13)))
            scores[q["id"]] = min(q["full_score"], round(q["full_score"] * v))
        students.append({"id": f"s{idx+1}", "name": name, "scores": scores})
    return {
        "major_id": mid,
        "school": "武汉江夏职业技术学院",
        "grade": major["grade"],
        "class_name": class_name,
        "subject": "专业综合能力测评",
        "exam_name": "2025-2026学年专业技能测评",
        "exam_date": "2026-06-18",
        "full_score": 100,
        "questions": questions,
        "students": students,
    }


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    # 只清理内置三个专业的样数据，避免误删后台新建的班级（assess_<uuid>.json）
    for mid in ("soft", "ai", "mech"):
        for p in DATA.glob(f"assess_{mid}*.json"):
            p.unlink()
    catalog = {"majors": []}
    for m in MAJORS:
        mid = m["major_id"]
        c1 = m["class_name"]
        c2 = c1.replace("1班", "2班") if "1班" in c1 else f"{c1}2班"
        for cname, names, suffix in ((c1, NAMES_1[mid], "1"), (c2, NAMES_2[mid], "2")):
            exam = make_exam(m, cname, names)
            fname = f"assess_{mid}{suffix}.json"
            (DATA / fname).write_text(json.dumps(exam, ensure_ascii=False, indent=2), encoding="utf-8")
            print("generated", fname, "->", cname, len(exam["students"]), "students")
        catalog["majors"].append(
            {
                "major_id": mid,
                "name": m["name"],
                "icon": m["icon"],
                "ability_dims": m["ability_dims"],
                "courses": m["courses"],
                "assessment_id": f"assess_{mid}1",
                "class_name": c1,
                "grade": m["grade"],
            }
        )
    (DATA / "majors.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote majors.json")


if __name__ == "__main__":
    main()
