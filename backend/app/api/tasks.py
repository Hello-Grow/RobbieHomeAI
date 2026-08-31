from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.task import Task
from ..security.auth import require_api_key

router = APIRouter(prefix="/api/tasks", tags=["tasks"], dependencies=[Depends(require_api_key)])

class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    due_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=5000)

@router.get("")
def list_tasks(db: Session = Depends(get_db)):
    return list(db.scalars(select(Task).order_by(Task.completed, Task.due_at)))

@router.post("")
def create_task(body: TaskIn, db: Session = Depends(get_db)):
    task = Task(**body.model_dump()); db.add(task); db.commit(); db.refresh(task); return task

@router.post("/{task_id}/complete")
def complete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if not task: raise HTTPException(404, "Task not found")
    task.completed = True; db.commit(); return {"ok": True}
