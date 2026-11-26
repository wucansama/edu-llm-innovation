from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

from ..security import require_admin
from ..services import accounts, generator, store
from ..services.analyzer import analyze_class, load_scores
from ..services.catalog import get_major, list_majors
from ..services.exams import delete_exam, list_exams, read_raw, resolve, save_raw
from ..services.reset import reset_demo_data

router = APIRouter(prefix="/api/admin", tags=["后台管理"], dependencies=[Depends(require_admin)])


class MajorReq(BaseModel):
    name: str
    icon: str = "📘"
    ability_dims: str = "基础理论,实践操作,问题分析,工具应用,团队协作,职业规范"
    courses: str = "专业核心课"
    grade: str = "2025级"
    first_class_name: str = ""
    student_count: int = 0


class ClassReq(BaseModel):
    major_id: str
    class_name: str
    grade: str = "2025级"
    student_count: int = 0


class StudentReq(BaseModel):
    exam_id: str
    name: str


class StudentUpdateReq(BaseModel):
    exam_id: str
    student_id: str
    name: str


class ScoresReq(BaseModel):
    exam_id: str
    student_id: str
    scores: dict[str, float]


class UploadReq(BaseModel):
    exam_id: str
    csv: str = ""


class TeacherReq(BaseModel):
    username: str
    name: str
    title: str = ""
    major_id: str = ""
    password: str = "123456"


class TeacherUpdateReq(BaseModel):
    username: str
    name: str | None = None
    title: str | None = None
    major_id: str | None = None
    password: str | None = None


def _split(text: str) -> list[str]:
    parts = [p.strip() for p in (text or "").replace("，", ",").split(",")]
    return [p for p in parts if p] or ["专业核心课"]


def _overview() -> list[dict]:
    exams = list_exams()
    out = []
    for m in list_majors():
        classes = [e for e in exams if e.get("major_id") == m["major_id"]]
        out.append({**m, "assessments": classes})
    return out


@router.get("/overview")
def overview():
    return {"majors": _overview()}


def _log(admin: dict, action: str, target: str = "") -> None:
    try:
        store.add_log(admin.get("username", "admin"), action, target)
    except Exception:
        pass


@router.post("/major")
def create_major(req: MajorReq, admin: dict = Depends(require_admin)):
    major_id = generator._new_id("m")
    major = {
        "major_id": major_id,
        "name": req.name,
        "icon": req.icon or "📘",
        "ability_dims": _split(req.ability_dims),
        "courses": _split(req.courses),
        "class_name": req.first_class_name or f"{req.name}{req.grade}1班",
        "grade": req.grade,
        "custom": True,
    }
    store.add_major(major)
    exam_id = generator.make_assessment(major, major["class_name"], req.grade, max(0, min(60, req.student_count)))
    _log(admin, "新增专业", f"{req.name}({major_id})")
    return {"major": major, "exam_id": exam_id, "majors": _overview()}


@router.delete("/major/{major_id}")
def remove_major(major_id: str, admin: dict = Depends(require_admin)):
    for e in list_exams():
        if e.get("major_id") == major_id:
            delete_exam(e["exam_id"])
    store.remove_major(major_id)
    _log(admin, "删除专业", major_id)
    return {"ok": True, "majors": _overview()}


@router.post("/class")
def create_class(req: ClassReq, admin: dict = Depends(require_admin)):
    major = next((m for m in list_majors() if m["major_id"] == req.major_id), None)
    if not major:
        raise HTTPException(status_code=404, detail=f"找不到专业 {req.major_id}")
    exam_id = generator.make_assessment(major, req.class_name, req.grade, max(0, min(60, req.student_count)))
    _log(admin, "新增班级", req.class_name)
    return {"exam_id": exam_id, "class_name": req.class_name}


@router.delete("/class/{exam_id}")
def remove_class(exam_id: str, admin: dict = Depends(require_admin)):
    if not delete_exam(exam_id):
        raise HTTPException(status_code=404, detail=f"找不到班级 {exam_id}")
    _log(admin, "删除班级", exam_id)
    return {"ok": True}


@router.get("/students")
def students(exam_id: str):
    raw = read_raw(exam_id)
    return {
        "exam_id": exam_id,
        "class_name": raw.get("class_name", ""),
        "major_id": raw.get("major_id", ""),
        "questions": [{"id": q["id"], "knowledge_point": q["knowledge_point"], "full_score": q["full_score"]} for q in raw["questions"]],
        "students": [{"id": s["id"], "name": s["name"], "total": sum(v or 0 for v in s["scores"].values())} for s in raw["students"]],
    }


@router.post("/student")
def add_student(req: StudentReq, admin: dict = Depends(require_admin)):
    raw = read_raw(req.exam_id)
    new_id = f"s{len(raw['students']) + 1}"
    while any(s["id"] == new_id for s in raw["students"]):
        new_id = "s" + str(int(new_id[1:]) + 1)
    raw["students"].append({"id": new_id, "name": req.name, "scores": {q["id"]: None for q in raw["questions"]}})
    save_raw(req.exam_id, raw)
    _log(admin, "新增学生", f"{req.name} @ {req.exam_id}")
    return {"ok": True, "student_id": new_id}


@router.delete("/student")
def delete_student(exam_id: str, student_id: str, admin: dict = Depends(require_admin)):
    raw = read_raw(exam_id)
    before = len(raw["students"])
    raw["students"] = [s for s in raw["students"] if s["id"] != student_id]
    if len(raw["students"]) == before:
        raise HTTPException(status_code=404, detail="找不到该学生")
    save_raw(exam_id, raw)
    _log(admin, "删除学生", f"{student_id} @ {exam_id}")
    return {"ok": True}


@router.put("/student")
def update_student(req: StudentUpdateReq, admin: dict = Depends(require_admin)):
    raw = read_raw(req.exam_id)
    name = (req.name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="姓名不能为空")
    stu = next((s for s in raw["students"] if s["id"] == req.student_id), None)
    if not stu:
        raise HTTPException(status_code=404, detail="找不到该学生")
    if any(s["name"] == name and s["id"] != req.student_id for s in raw["students"]):
        raise HTTPException(status_code=400, detail=f"姓名 {name} 已存在")
    old = stu["name"]
    stu["name"] = name
    save_raw(req.exam_id, raw)
    _log(admin, "修改学生姓名", f"{old} → {name}")
    return {"ok": True}




# ---------------- 按科目成绩上传与自动统计 ----------------
class SubjectUploadReq(BaseModel):
    exam_id: str
    subject: str = ""
    full_score: float = 100
    csv: str = ""


def _find_or_create_student(raw: dict, name: str) -> dict:
    stu = next((s for s in raw["students"] if s["name"] == name), None)
    if stu is None:
        sid = f"s{len(raw['students']) + 1}"
        while any(s["id"] == sid for s in raw["students"]):
            sid = "s" + str(int(sid[1:]) + 1)
        stu = {"id": sid, "name": name, "scores": {q["id"]: None for q in raw["questions"]}}
        raw["students"].append(stu)
    return stu


def _save_subject_score(raw: dict, subject: str, name: str, score, full: float = 100):
    raw.setdefault("subjects", {})
    raw.setdefault("subject_full", {})
    stu = _find_or_create_student(raw, name)
    val = max(0.0, min(float(full), float(score)))
    raw["subjects"].setdefault(subject, {})[stu["id"]] = val
    raw["subject_full"][subject] = float(full)
    return stu


def _subject_list(raw: dict) -> list:
    """本专业科目（专业课）+ 已上传的其他科目。"""
    major = get_major(raw.get("major_id", "")) or {}
    subs = list(major.get("courses", []))
    for k in raw.get("subjects", {}).keys():
        if k not in subs:
            subs.append(k)
    return subs


def _subject_stats(raw: dict) -> list:
    subs = raw.get("subjects", {})
    out = []
    for subj in _subject_list(raw):
        m = subs.get(subj, {})
        vals = [v for v in m.values() if v is not None]
        full = float(raw.get("subject_full", {}).get(subj, 100)) or 100.0
        if not vals:
            out.append({"subject": subj, "count": 0, "avg": None, "max": None,
                        "min": None, "pass_rate": None, "full_score": full})
            continue
        out.append({
            "subject": subj, "count": len(vals),
            "avg": round(sum(vals) / len(vals), 1),
            "max": round(max(vals), 1), "min": round(min(vals), 1),
            "pass_rate": round(sum(1 for v in vals if v >= full * 0.6) / len(vals) * 100, 1),
            "full_score": full,
        })
    return out


@router.get("/scores/subjects")
def subject_stats(exam_id: str):
    raw = read_raw(exam_id)
    return {"exam_id": exam_id, "subjects": _subject_stats(raw), "subject_full": raw.get("subject_full", {})}


@router.get("/scores/subject/options")
def subject_options(exam_id: str):
    """返回该班级可选科目：公共基础课 + 本专业课程 + 已上传科目。"""
    raw = read_raw(exam_id)
    major = get_major(raw.get("major_id", "")) or {}
    public = ["语文", "数学", "英语", "思想政治", "计算机应用基础", "体育与健康",
              "职业素养", "军事理论", "创新创业基础"]
    major_courses = major.get("courses", [])
    existing = list(raw.get("subjects", {}).keys())
    return {
        "major_id": raw.get("major_id", ""),
        "major_name": major.get("name", ""),
        "class_name": raw.get("class_name", ""),
        "public": public,
        "major": major_courses,
        "existing": existing,
    }


@router.get("/scores/subject/matrix")
def subject_matrix(exam_id: str):
    """每个学生每一科目分数 + 汇总（总分 / 平均）。"""
    raw = read_raw(exam_id)
    subs = raw.get("subjects", {})
    subjects = _subject_list(raw)
    rows = []
    for s in raw["students"]:
        sc = {subj: subs.get(subj, {}).get(s["id"]) for subj in subjects}
        vals = [v for v in sc.values() if v is not None]
        rows.append({
            "id": s["id"], "name": s["name"], "scores": sc,
            "total": round(sum(vals), 1) if vals else 0,
            "avg": round(sum(vals) / len(vals), 1) if vals else 0,
            "count": len(vals),
        })
    rows.sort(key=lambda r: -r["total"])
    return {"exam_id": exam_id, "subjects": subjects, "students": rows}


@router.get("/scores/subject/template")
def subject_template(exam_id: str, subject: str = "语文", full_score: float = 100):
    raw = read_raw(exam_id)
    lines = ["姓名,科目,分数"]
    for s in raw["students"]:
        lines.append(f"{s['name']},{subject},")
    return {"exam_id": exam_id, "subject": subject, "full_score": full_score, "csv": "\n".join(lines)}


def _ingest_subject_rows(raw: dict, rows: list[list], default_subject: str, full_score: float):
    if not rows:
        raise HTTPException(status_code=400, detail="文件内容为空")
    header = [str(c).strip() for c in rows[0]]
    name_col = next((i for i, c in enumerate(header) if "姓名" in c or c.lower() == "name"), 0)
    has_subject = any("科目" in c or c.lower() == "subject" for c in header)
    subj_col = next((i for i, c in enumerate(header) if "科目" in c or c.lower() == "subject"), -1)
    score_col = next((i for i, c in enumerate(header) if "分数" in c or "成绩" in c or c.lower() in ("score", "分")), -1)
    if score_col == -1:
        cand = [i for i in range(len(header)) if i not in (name_col, subj_col)]
        score_col = cand[-1] if cand else 1
    count = 0
    for r in rows[1:]:
        if name_col >= len(r) or not str(r[name_col]).strip():
            continue
        name = str(r[name_col]).strip()
        if name in ("姓名", "名字", "学生姓名") or name.startswith("满分"):
            continue
        subj = str(r[subj_col]).strip() if (has_subject and subj_col < len(r) and str(r[subj_col]).strip()) else (default_subject or "科目")
        txt = str(r[score_col]).strip() if score_col < len(r) else ""
        if txt == "" or txt.lower() in ("none", "-", "未作答"):
            continue
        try:
            num = float(txt)
        except ValueError:
            continue
        _save_subject_score(raw, subj, name, num, full_score)
        count += 1
    return count


@router.post("/scores/subject/upload")
def subject_upload(req: SubjectUploadReq, admin: dict = Depends(require_admin)):
    raw = read_raw(req.exam_id)
    csv = (req.csv or "").strip()
    if not csv:
        raise HTTPException(status_code=400, detail="请粘贴科目成绩（表头：姓名,科目,分数 或 姓名,分数）")
    rows = [r for r in csv.replace("\r", "").split("\n") if r.strip()]
    count = _ingest_subject_rows(raw, [ln.split(",") for ln in rows], req.subject, req.full_score)
    save_raw(req.exam_id, raw)
    _log(admin, "科目成绩上传", f"{count} 条 @ {req.exam_id}")
    return {"ok": True, "updated": count, "subjects": _subject_stats(raw)}


@router.post("/scores/subject/upload_file")
async def subject_upload_file(exam_id: str, subject: str = "", full_score: float = 100, file: UploadFile = File(...), admin: dict = Depends(require_admin)):
    raw = read_raw(exam_id)
    content = await file.read()
    fname = (file.filename or "").lower()
    if fname.endswith(".xlsx") or fname.endswith(".xlsm") or content[:2] == b"PK":
        rows = _parse_xlsx(content)
    else:
        rows = [ln.split(",") for ln in content.decode("utf-8-sig", errors="ignore").replace("\r", "").split("\n") if ln.strip()]
    count = _ingest_subject_rows(raw, rows, subject, full_score)
    save_raw(exam_id, raw)
    _log(admin, "科目成绩文件上传", f"{count} 条 @ {exam_id}（{file.filename}）")
    return {"ok": True, "updated": count, "subjects": _subject_stats(raw), "filename": file.filename}


@router.get("/scores/template")
def scores_template(exam_id: str):
    raw = read_raw(exam_id)
    qids = [q["id"] for q in raw["questions"]]
    lines = ["姓名," + ",".join(qids)]
    for s in raw["students"]:
        lines.append(s["name"] + "," + ",".join(str(s["scores"].get(q) if s["scores"].get(q) is not None else "") for q in qids))
    return {"exam_id": exam_id, "qids": qids, "csv": "\n".join(lines)}


def _apply_scores(raw: dict, name: str, values: list) -> str:
    qs = raw["questions"]
    stu = next((s for s in raw["students"] if s["name"] == name), None)
    if stu is None:
        stu_id = f"s{len(raw['students']) + 1}"
        while any(s["id"] == stu_id for s in raw["students"]):
            stu_id = "s" + str(int(stu_id[1:]) + 1)
        stu = {"id": stu_id, "name": name, "scores": {}}
        raw["students"].append(stu)
    for q, v in zip(qs, values):
        txt = str(v).strip()
        if txt == "":
            stu["scores"][q["id"]] = None
        else:
            try:
                num = float(txt)
            except ValueError:
                num = 0.0
            stu["scores"][q["id"]] = max(0.0, min(float(q["full_score"]), num))
    return stu["id"]


@router.post("/scores/upload")
def upload_scores(req: UploadReq, admin: dict = Depends(require_admin)):
    raw = read_raw(req.exam_id)
    csv = (req.csv or "").strip()
    if not csv:
        raise HTTPException(status_code=400, detail="请粘贴成绩数据（首行为表头）")
    count = _ingest_rows(raw, [r for r in csv.replace("\r", "").split("\n") if r.strip()])
    save_raw(req.exam_id, raw)
    _log(admin, "粘贴上传成绩", f"{count} 名学生 @ {req.exam_id}")
    return {"ok": True, "updated": count}


def _parse_xlsx(content: bytes) -> list[list]:
    try:
        import openpyxl
    except ImportError:
        raise HTTPException(status_code=500, detail="服务器缺少 openpyxl 依赖")
    from io import BytesIO

    wb = openpyxl.load_workbook(BytesIO(content), data_only=True, read_only=True)
    ws = wb.active
    rows = []
    for row in ws.iter_rows(values_only=True):
        if row is None or all(c is None or str(c).strip() == "" for c in row):
            continue
        rows.append(["" if c is None else str(c).strip() for c in row])
    return rows


def _ingest_rows(raw: dict, rows: list[list]) -> int:
    if not rows:
        raise HTTPException(status_code=400, detail="文件内容为空")
    qids = [q["id"] for q in raw["questions"]]
    header = [str(c).strip() for c in rows[0]]
    lower = [c.lower() for c in header]
    name_col = 0
    if any("姓名" in c or c == "name" for c in header):
        name_col = next(i for i, c in enumerate(header) if "姓名" in c or c.lower() == "name")
    elif len(header) > 1 and ("学号" in header[0] or "id" in lower[0]):
        name_col = next((i for i, c in enumerate(header) if "姓名" in c or c.lower() == "name"), 1)

    col_to_qid: dict[int, str] = {}
    if any(h in qids for h in header):
        col_to_qid = {i: h for i, h in enumerate(header) if h in qids}
    else:
        data_cols = [i for i in range(len(header)) if i != name_col]
        col_to_qid = {i: qids[k] for k, i in enumerate(data_cols) if k < len(qids)}
    if not col_to_qid:
        raise HTTPException(status_code=400, detail="未识别到题目列（表头应包含 q1..qN 或按顺序排列）")

    count = 0
    for r in rows[1:]:
        if name_col >= len(r) or not str(r[name_col]).strip():
            continue
        name = str(r[name_col]).strip()
        if name in ("姓名", "名字", "学生姓名") or name.startswith("满分"):
            continue
        student = next((s for s in raw["students"] if s["name"] == name), None)
        if student is None:
            sid = f"s{len(raw['students']) + 1}"
            while any(s["id"] == sid for s in raw["students"]):
                sid = "s" + str(int(sid[1:]) + 1)
            student = {"id": sid, "name": name, "scores": {qid: None for qid in qids}}
            raw["students"].append(student)
        for ci, qid in col_to_qid.items():
            full = next(q["full_score"] for q in raw["questions"] if q["id"] == qid)
            txt = str(r[ci]).strip() if ci < len(r) else ""
            if txt == "" or txt.lower() in ("none", "未作答", "-"):
                student["scores"][qid] = None
            else:
                try:
                    num = float(txt)
                except ValueError:
                    num = 0.0
                student["scores"][qid] = max(0.0, min(float(full), num))
        count += 1
    return count


@router.post("/scores/upload_file")
async def upload_scores_file(exam_id: str, file: UploadFile = File(...), admin: dict = Depends(require_admin)):
    raw = read_raw(exam_id)
    content = await file.read()
    name = (file.filename or "").lower()
    if name.endswith(".xlsx") or name.endswith(".xlsm") or content[:2] == b"PK":
        rows = _parse_xlsx(content)
    else:
        rows = [r for r in content.decode("utf-8-sig", errors="ignore").replace("\r", "").split("\n") if r.strip()]
    count = _ingest_rows(raw, rows)
    save_raw(exam_id, raw)
    _log(admin, "文件上传成绩", f"{count} 名学生 @ {exam_id}（{file.filename}）")
    return {"ok": True, "updated": count, "filename": file.filename}


@router.get("/scores/sample")
def scores_sample(exam_id: str):
    import openpyxl
    from io import BytesIO

    raw = read_raw(exam_id)
    qids = [q["id"] for q in raw["questions"]]
    fulls = [q["full_score"] for q in raw["questions"]]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "成绩上传样表"
    ws.append(["学号", "姓名"] + qids)
    for c in range(3, 3 + len(qids)):
        ws.cell(row=2, column=c, value=f"满分{fills_full(fulls[c-3])}")
    for i, s in enumerate(raw["students"]):
        row = [s["id"], s["name"]] + [s["scores"].get(q) if s["scores"].get(q) is not None else "" for q in qids]
        ws.append(row)
    for _ in range(3):
        ws.append(["", ""] + ["" for _ in qids])
    for col, _ in enumerate(["学号", "姓名"] + qids, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 12
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    headers = {"Content-Disposition": f'attachment; filename="scores_sample_{exam_id}.xlsx"'}
    return Response(content=buf.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers=headers)


def fills_full(v) -> str:
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else str(f)
    except Exception:
        return str(v)


@router.post("/scores")
def set_scores(req: ScoresReq):
    raw = read_raw(req.exam_id)
    stu = next((s for s in raw["students"] if s["id"] == req.student_id), None)
    if not stu:
        raise HTTPException(status_code=404, detail="找不到该学生")
    for qid, val in req.scores.items():
        full = next((q["full_score"] for q in raw["questions"] if q["id"] == qid), None)
        if full is None:
            continue
        stu["scores"][qid] = None if val is None else max(0.0, min(float(full), float(val)))
    save_raw(req.exam_id, raw)
    return {"ok": True}


@router.get("/teachers")
def teachers():
    return {
        "teachers": accounts.list_teachers(),
        "majors": [{"major_id": m["major_id"], "name": m["name"], "icon": m["icon"]} for m in list_majors()],
    }


@router.post("/teacher")
def create_teacher(req: TeacherReq, admin: dict = Depends(require_admin)):
    uname = (req.username or "").strip().lower()
    name = (req.name or "").strip()
    if not uname or not name:
        raise HTTPException(status_code=400, detail="账号与姓名不能为空")
    if uname in accounts.all_users():
        raise HTTPException(status_code=400, detail=f"账号 {uname} 已存在")
    store.add_teacher({"username": uname, "name": name, "title": req.title, "major_id": req.major_id, "password": req.password or "123456"})
    store.unhide_teacher(uname)
    _log(admin, "新增教师", f"{name}({uname})")
    return {"ok": True, "teachers": accounts.list_teachers()}


@router.put("/teacher")
def update_teacher(req: TeacherUpdateReq, admin: dict = Depends(require_admin)):
    cur = accounts.all_users().get(req.username)
    if not cur or cur.get("role") != "teacher":
        raise HTTPException(status_code=404, detail="找不到该教师")
    patch = {
        "name": req.name or cur.get("name"),
        "title": req.title if req.title is not None else cur.get("title", ""),
        "major_id": req.major_id if req.major_id is not None else cur.get("major_id", ""),
        "password": req.password or cur.get("password", "123456"),
    }
    if not store.update_teacher(req.username, patch):
        store.add_teacher({"username": req.username, **patch})
    _log(admin, "修改教师", f"{patch['name']}({req.username})")
    return {"ok": True, "teachers": accounts.list_teachers()}


@router.delete("/teacher/{username}")
def delete_teacher(username: str, admin: dict = Depends(require_admin)):
    uname = (username or "").strip().lower()
    if uname == "admin":
        raise HTTPException(status_code=400, detail="内置管理员账号不可删除")
    if uname == admin.get("username"):
        raise HTTPException(status_code=400, detail="不能删除当前登录账号")
    if not store.remove_teacher(uname):
        store.hide_teacher(uname)
    _log(admin, "删除教师", uname)
    return {"ok": True, "teachers": accounts.list_teachers()}


@router.get("/logs")
def get_logs():
    return {"logs": sorted(store.logs(), key=lambda x: x.get("id", 0), reverse=True)[:200]}


@router.post("/reset")
def reset_data(admin: dict = Depends(require_admin)):
    """恢复初始测评数据并清空动态专业/教师/留言/日志。"""
    result = reset_demo_data()
    _log(admin, "重置演示数据", "")
    return {**result, "majors": _overview()}


@router.get("/dashboard")
def dashboard():
    majors = _overview()
    exams = list_exams()
    total_students = sum(len(e.get("students", [])) for e in exams)
    tier_dist: dict[str, int] = {}
    ability_sum: dict[str, list[float]] = {}
    major_rows = []
    for m in majors:
        st = 0
        avgs = []
        for a in m["assessments"]:
            try:
                stats = analyze_class(load_scores(resolve(a["exam_id"])))
            except Exception:
                continue
            st += stats["student_count"]
            avgs.append(stats["avg"])
            for t, c in (stats.get("tier_dist") or {}).items():
                tier_dist[t] = tier_dist.get(t, 0) + c
            for ab in stats.get("ability_mastery", []):
                ability_sum.setdefault(ab["name"], []).append(ab["mastery"])
        major_rows.append({
            "major_id": m["major_id"], "name": m["name"], "icon": m["icon"],
            "class_count": len(m["assessments"]), "student_count": st,
            "avg": round(sum(avgs) / len(avgs), 1) if avgs else 0.0,
            "custom": bool(m.get("custom")),
        })
    ability_avg = sorted(
        [{"name": k, "mastery": round(sum(v) / len(v), 1), "classes": len(v)} for k, v in ability_sum.items()],
        key=lambda x: x["mastery"], reverse=True,
    )
    msgs = store.all_messages()
    return {
        "totals": {
            "majors": len(majors),
            "classes": sum(r["class_count"] for r in major_rows),
            "students": sum(r["student_count"] for r in major_rows),
            "teachers": len(accounts.list_teachers()),
            "messages": len(msgs),
            "custom_majors": sum(1 for m in majors if m.get("custom")),
        },
        "tier_dist": tier_dist,
        "ability_avg": ability_avg,
        "majors": major_rows,
        "recent_messages": sorted(msgs, key=lambda m: m.get("id", 0), reverse=True)[:6],
    }


@router.get("/messages")
def all_messages():
    return {"messages": sorted(store.all_messages(), key=lambda m: m.get("id", 0), reverse=True)}
