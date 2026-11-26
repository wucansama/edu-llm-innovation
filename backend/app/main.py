from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .llm.client import llm
from . import config
from .routers import admin, auth, catalog, grading, learning, lesson, messages, student, teacher, tutor
from .services.exams import ExamNotFound

app = FastAPI(
    title="智教学 · 大学生技能教学 AI 智能体平台",
    description="面向职业院校技能教学的 AI 智能体平台：教师端 + 学生端（原型）",
    version="0.3.0",
)

app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(admin.router)
app.include_router(messages.router)
app.include_router(learning.router)
app.include_router(lesson.router)
app.include_router(grading.router)
app.include_router(tutor.router)
app.include_router(teacher.router)
app.include_router(student.router)

STATIC_DIR = config.BACKEND_DIR / "app" / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.exception_handler(ExamNotFound)
async def exam_not_found(request: Request, exc: ExamNotFound):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.get("/", include_in_schema=False)
def index():
    resp = FileResponse(str(STATIC_DIR / "index.html"))
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/api/health", tags=["系统"])
def health():
    return {"status": "ok", "provider": llm.provider, "model": llm.model_label}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=config.PORT)
