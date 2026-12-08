from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import ProjectCreate, ProjectOut
from app.services import get_current_user, project_service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectOut])
def get_projects(_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return project_service.list_projects(db)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, _user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return project_service.create_project(db, payload.name, payload.description, payload.id)
