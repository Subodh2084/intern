from datetime import date
import re
from typing import Optional
from pydantic import BaseModel, Field, field_validator

VALID_STATUSES = ("PENDING", "IN_PROGRESS", "COMPLETED")
VALID_PRIORITIES = ("LOW", "MEDIUM", "HIGH")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def clean_text(value, field_name: str, max_len: int) -> str:
    if value is None or not isinstance(value, str):
        raise ValueError(f"{field_name} is required")
    cleaned = value.strip()
    if not cleaned or len(cleaned) > max_len:
        raise ValueError(f"{field_name} must be 1 to {max_len} characters")
    return cleaned


def clean_description(value) -> str:
    if value is None:
        return ""
    if not isinstance(value, str) or len(value) > 1000:
        raise ValueError("description max length is 1000")
    return value


def clean_email(value: str) -> str:
    cleaned = value.strip().lower()
    if not EMAIL_PATTERN.match(cleaned):
        raise ValueError("Invalid email address")
    return cleaned


def check_choice(value: str, allowed: tuple[str, ...], field_name: str) -> str:
    if value not in allowed:
        raise ValueError(f"{field_name} must be one of: {', '.join(allowed)}")
    return value


def parse_due_date(value):
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not DATE_PATTERN.match(value.strip()):
        raise ValueError("dueDate must be in YYYY-MM-DD format")
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise ValueError("dueDate is not a valid calendar date")


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    role: str


class AuthResponse(BaseModel):
    token: str
    user: UserOut


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        return clean_text(v, "name", 120)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v):
        return clean_email(v)


class LoginRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v):
        return clean_email(v)


class ProjectCreate(BaseModel):
    id: Optional[str] = None
    name: str
    description: str = ""

    @field_validator("id")
    @classmethod
    def validate_id(cls, v):
        if v is None or not v.strip():
            return None
        return clean_text(v, "id", 36)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        return clean_text(v, "name", 120)

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, v):
        return clean_description(v)


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str


class TaskCreate(BaseModel):
    title: str
    description: str = ""
    status: str = "PENDING"
    priority: str = "MEDIUM"
    dueDate: Optional[date] = None
    projectId: str

    @field_validator("title")
    @classmethod
    def validate_title(cls, v):
        return clean_text(v, "title", 120)

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, v):
        return clean_description(v)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        return check_choice(v, VALID_STATUSES, "status")

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v):
        return check_choice(v, VALID_PRIORITIES, "priority")

    @field_validator("dueDate", mode="before")
    @classmethod
    def validate_due_date(cls, v):
        return parse_due_date(v)

    @field_validator("projectId")
    @classmethod
    def validate_project_id(cls, v):
        return clean_text(v, "projectId", 36)


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    dueDate: Optional[date] = None
    projectId: Optional[str] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v):
        return clean_text(v, "title", 120)

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, v):
        return clean_description(v)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        return check_choice(v, VALID_STATUSES, "status")

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v):
        return check_choice(v, VALID_PRIORITIES, "priority")

    @field_validator("dueDate", mode="before")
    @classmethod
    def validate_due_date(cls, v):
        return parse_due_date(v)

    @field_validator("projectId")
    @classmethod
    def validate_project_id(cls, v):
        return clean_text(v, "projectId", 36)


class TaskOut(BaseModel):
    id: str
    title: str
    description: str
    status: str
    priority: str
    dueDate: Optional[str] = None
    projectId: str
    ownerId: str
    createdAt: str
    updatedAt: str
