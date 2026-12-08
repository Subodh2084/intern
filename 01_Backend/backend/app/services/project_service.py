from sqlalchemy.orm import Session

from app.models import Project
from app.services.auth_service import AppError


def project_to_dict(project: Project):
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
    }


def list_projects(db: Session):
    projects = db.query(Project).order_by(Project.created_at.asc(), Project.id.asc()).all()
    return [project_to_dict(p) for p in projects]


def create_project(db: Session, name: str, description: str = "", project_id: str | None = None):
    clean_id = project_id.strip() if project_id else None
    if clean_id:
        if db.get(Project, clean_id):
            raise AppError(409, "CONFLICT", f"Project '{clean_id}' already exists")
        project = Project(id=clean_id, name=name.strip(), description=description)
    else:
        project = Project(name=name.strip(), description=description)

    db.add(project)
    db.commit()
    db.refresh(project)
    return project_to_dict(project)
