from datetime import date, timezone
from sqlalchemy.orm import Session

from app.database import utc_now
from app.models import Project, Task
from app.schemas import VALID_PRIORITIES, VALID_STATUSES, TaskUpdate, check_choice, clean_description, clean_text, parse_due_date
from app.services.auth_service import AppError


def to_iso(dt):
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def task_to_dict(task: Task):
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "priority": task.priority,
        "dueDate": task.due_date.isoformat() if isinstance(task.due_date, date) else None,
        "projectId": task.project_id,
        "ownerId": task.owner_id,
        "createdAt": to_iso(task.created_at),
        "updatedAt": to_iso(task.updated_at),
    }


def find_owned_task(db: Session, task_id: str, owner_id: str) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise AppError(404, "NOT_FOUND", "Task not found")
    if task.owner_id != owner_id:
        raise AppError(403, "FORBIDDEN", "You cannot access another user's task")
    return task


def list_tasks(db: Session, owner_id: str, limit: int = 20, offset: int = 0, status: str | None = None):
    if limit < 1 or limit > 100:
        raise AppError(400, "BAD_REQUEST", "limit must be between 1 and 100")
    if offset < 0:
        raise AppError(400, "BAD_REQUEST", "offset must be 0 or greater")

    query = db.query(Task).filter(Task.owner_id == owner_id)
    if status:
        if status not in VALID_STATUSES:
            raise AppError(400, "BAD_REQUEST", "Invalid status filter")
        query = query.filter(Task.status == status)

    tasks = query.order_by(Task.created_at.desc(), Task.id.asc()).offset(offset).limit(limit).all()
    return [task_to_dict(t) for t in tasks]


def get_task(db: Session, task_id: str, owner_id: str):
    return task_to_dict(find_owned_task(db, task_id, owner_id))


def create_task(db: Session, owner_id: str, data: dict):
    try:
        title = clean_text(data.get("title"), "title", 120)
        description = clean_description(data.get("description"))
        status = check_choice(data.get("status", "PENDING"), VALID_STATUSES, "status")
        priority = check_choice(data.get("priority", "MEDIUM"), VALID_PRIORITIES, "priority")
        due_date = parse_due_date(data.get("dueDate"))
        project_id = clean_text(data.get("projectId"), "projectId", 36)
    except ValueError as exc:
        raise AppError(400, "BAD_REQUEST", str(exc))

    if not db.get(Project, project_id):
        raise AppError(404, "NOT_FOUND", "Project not found")

    now = utc_now()
    task = Task(
        title=title,
        description=description,
        status=status,
        priority=priority,
        due_date=due_date,
        project_id=project_id,
        owner_id=owner_id,
        created_at=now,
        updated_at=now,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task_to_dict(task)


def update_task(db: Session, task_id: str, owner_id: str, payload: TaskUpdate):
    task = find_owned_task(db, task_id, owner_id)
    sent = payload.model_fields_set

    if "projectId" in sent and payload.projectId is not None:
        if not db.get(Project, payload.projectId):
            raise AppError(404, "NOT_FOUND", "Project not found")
        task.project_id = payload.projectId

    for field in ("title", "description", "status", "priority"):
        if field in sent and getattr(payload, field) is not None:
            setattr(task, field, getattr(payload, field))

    if "dueDate" in sent:
        task.due_date = payload.dueDate

    if sent:
        task.updated_at = utc_now()
        db.commit()
        db.refresh(task)

    return task_to_dict(task)


def delete_task(db: Session, task_id: str, owner_id: str) -> bool:
    task = find_owned_task(db, task_id, owner_id)
    db.delete(task)
    db.commit()
    return True
