from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Literal, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

# Package ki tarah (uvicorn src.sup.runserver:app) aur seedha
# (python runserver.py) dono tarah se chalne ke liye
try:
    from .server import (
        DBError,
        init_db,
        add_task,
        get_task,
        list_tasks,
        list_categories,
        weekly_summary,
        update_task,
        mark_completed_task,
        reopen_task,
        delete_task,
    )
except ImportError:
    from server import (
        DBError,
        init_db,
        add_task,
        get_task,
        list_tasks,
        list_categories,
        weekly_summary,
        update_task,
        mark_completed_task,
        reopen_task,
        delete_task,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Server is waking up, lowkey excited...")
    try:
        init_db()
    except DBError as e:
        print(f"DB setup flopped, big L: {e}")
        raise  # DB ke bina server chalana bekaar hai, so we out
    yield
    print("Server is signing off, aight bet")


app = FastAPI(title="Todo API", lifespan=lifespan)

# Frontend (Next.js / React) se calls allow karne ke liye
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Exception handlers ----------

@app.exception_handler(DBError)
async def db_error_handler(request: Request, exc: DBError):
    print(f"[DB ERROR] {request.method} {request.url.path} -> {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "DB is acting sus rn, try again in a bit"},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    details = [
        {"field": ".".join(str(x) for x in e["loc"]), "msg": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"error": "Input is giving invalid vibes", "details": details},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    print(f"[UNHANDLED] {request.method} {request.url.path} -> {exc!r}")
    return JSONResponse(
        status_code=500,
        content={"error": "Server went off the rails fr, not ur fault"},
    )


# ---------- Schemas ----------

class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    desc: str = Field(default="", max_length=500)
    due_date: Optional[date] = None                 # "2026-10-25"
    priority: int = Field(default=2, ge=1, le=3)    # 1 low, 2 medium, 3 high
    category: str = Field(default="General", min_length=1, max_length=30)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title can't be empty, that's mid")
        return v

    @field_validator("category")
    @classmethod
    def category_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("category can't be blank, pick a lane bestie")
        return v


class TaskOut(BaseModel):
    id: int
    date: str
    title: str
    description: str
    is_completed: bool
    due_date: Optional[str] = None
    priority: int
    category: str
    completed_at: Optional[str] = None


def not_found():
    return HTTPException(status_code=404, detail="Task not found, no cap")


def due_str(task: TaskIn):
    return task.due_date.isoformat() if task.due_date else None


# ---------- Routes ----------

@app.get("/")
def root():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {"message": f"Todo API is up and vibing, time: {now}"}


@app.post("/add-task", status_code=201)
def create_task(task: TaskIn):
    add_task(task.title, task.desc, due_str(task), task.priority, task.category)
    return {"task_created": True}


@app.get("/tasks", response_model=list[TaskOut])
def get_tasks(
    search: Optional[str] = None,
    category: Optional[str] = None,
    priority: Optional[int] = Query(None, ge=1, le=3),
    done: Optional[bool] = None,
    due: Optional[Literal["today", "overdue", "upcoming"]] = None,
    sort: Literal["due_date", "priority", "newest", "title"] = "due_date",
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
):
    return list_tasks(
        search=search, category=category, priority=priority, done=done,
        due=due, sort=sort, limit=limit, offset=(page - 1) * limit,
    )


# NOTE: static routes (/tasks/today etc.) /tasks/{task_id} se pehle rakhna zaroori hai

@app.get("/tasks/today", response_model=list[TaskOut])
def tasks_today():
    return list_tasks(due="today", done=False)


@app.get("/tasks/overdue", response_model=list[TaskOut])
def tasks_overdue():
    return list_tasks(due="overdue")


@app.get("/tasks/completed", response_model=list[TaskOut])
def get_completed_tasks():
    return list_tasks(done=True, sort="newest")


@app.get("/tasks/{task_id}", response_model=TaskOut)
def read_task(task_id: int):
    task = get_task(task_id)
    if task is None:
        raise not_found()
    return task


@app.put("/tasks/{task_id}")
def edit_task(task_id: int, task: TaskIn):
    rows = update_task(
        task_id, task.title, task.desc, due_str(task), task.priority, task.category
    )
    if rows == 0:
        raise not_found()
    return {"updated": True}


@app.patch("/tasks/{task_id}/complete")
def complete(task_id: int):
    if mark_completed_task(task_id) == 0:
        raise not_found()
    return {"completed": True}


@app.patch("/tasks/{task_id}/reopen")
def reopen(task_id: int):
    if reopen_task(task_id) == 0:
        raise not_found()
    return {"reopened": True}


@app.delete("/tasks/{task_id}")
def remove(task_id: int):
    if delete_task(task_id) == 0:
        raise not_found()
    return {"deleted": True}


@app.get("/categories")
def get_categories():
    return list_categories()


@app.get("/summary/weekly")
def get_weekly_summary(days: int = Query(7, ge=1, le=90)):
    return weekly_summary(days)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
