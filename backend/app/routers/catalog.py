from fastapi import APIRouter, Depends

from ..security import current_user
from ..services import catalog
from ..services.access import filter_exams
from ..services.exams import list_exams

router = APIRouter(prefix="/api/catalog", tags=["专业目录"])


@router.get("/majors")
def majors(user: dict = Depends(current_user)):
    exams = filter_exams(user, list_exams())
    majors_list = catalog.list_majors()
    if user.get("role") == "student":
        majors_list = [m for m in majors_list if m["major_id"] == user.get("major_id")]
    elif user.get("role") == "teacher" and user.get("major_id"):
        majors_list = [m for m in majors_list if m["major_id"] == user.get("major_id")]
    out = []
    for m in majors_list:
        related = [e for e in exams if e.get("major_id") == m["major_id"]]
        out.append({**m, "assessments": related})
    return {"majors": out, "role": user.get("role")}
