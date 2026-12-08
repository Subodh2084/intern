import argparse

from app.database import Base, SessionLocal, engine
from app.models import Project, User
from app.services import hash_password

SAMPLE_PROJECTS = [
    {"id": "p1", "name": "HR Management", "description": "Sample project"},
    {"id": "p2", "name": "Employee Dashboard", "description": "Sample project"},
]

SAMPLE_USERS = [
    ("Student One", "student1@example.test", "ExamStudent!2026"),
    ("Student Two", "student2@example.test", "ExamStudent!2026"),
]


def init_database(target_engine=engine, session_factory=SessionLocal, include_users=False):
    Base.metadata.create_all(bind=target_engine)
    projects_added = 0
    users_added = 0

    with session_factory() as db:
        for item in SAMPLE_PROJECTS:
            if not db.get(Project, item["id"]):
                db.add(Project(**item))
                projects_added += 1

        if include_users:
            for name, email, password in SAMPLE_USERS:
                if not db.query(User).filter(User.email == email).first():
                    db.add(User(name=name, email=email, password_hash=hash_password(password), role="member"))
                    users_added += 1
        db.commit()

    return projects_added, users_added


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize PostgreSQL tables and sample projects.")
    parser.add_argument("--seed-users", action="store_true", help="Also seed Student One and Student Two.")
    args = parser.parse_args()
    projects_added, users_added = init_database(include_users=args.seed_users)
    print(f"Database initialized. Projects seeded: {projects_added}, Users seeded: {users_added}")
