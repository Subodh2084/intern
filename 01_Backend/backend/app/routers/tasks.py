from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import TaskCreate, TaskOut, TaskUpdate
from app.services import get_current_user, task_service

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
def get_tasks(
    limit: int = Query(default=20),
    offset: int = Query(default=0),
    status_filter: str | None = Query(default=None, alias="status"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return task_service.list_tasks(db, owner_id=user.id, limit=limit, offset=offset, status=status_filter)


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return task_service.get_task(db, task_id, user.id)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return task_service.create_task(db, user.id, payload.model_dump())


@router.put("/{task_id}", response_model=TaskOut)
def update_task(task_id: str, payload: TaskUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return task_service.update_task(db, task_id, user.id, payload)


@router.delete("/{task_id}", response_model=bool)
def delete_task(task_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return task_service.delete_task(db, task_id, user.id)
