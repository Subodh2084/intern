"""Automated tests covering health, auth, validation, ownership, REST, and GraphQL."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
import jwt

from app.config import JWT_ALGORITHM, JWT_SECRET
from tests.conftest import auth_headers, register_user


def test_health_and_cors(client: TestClient) -> None:
    response = client.get("/health", headers={"Origin": "http://127.0.0.1:5500"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers.get("access-control-allow-origin") == "http://127.0.0.1:5500"


def test_register_login_and_invalid_credentials(client: TestClient) -> None:
    reg = client.post(
        "/auth/register",
        json={
            "name": "Student One",
            "email": "student1@example.test",
            "password": "ExamStudent!2026",
        },
    )
    assert reg.status_code == 201
    reg_body = reg.json()
    assert reg_body["token"]
    assert reg_body["user"]["email"] == "student1@example.test"
    assert reg_body["user"]["role"] == "member"
    assert "password" not in reg_body["user"]
    assert "passwordHash" not in reg_body["user"]
    assert "password_hash" not in reg_body["user"]

    # Duplicate email rejected with 409
    dup = client.post(
        "/auth/register",
        json={
            "name": "Student One Again",
            "email": "STUDENT1@example.test",
            "password": "ExamStudent!2026",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "CONFLICT"

    # Valid login succeeds
    login_ok = client.post(
        "/auth/login",
        json={"email": "student1@example.test", "password": "ExamStudent!2026"},
    )
    assert login_ok.status_code == 200
    assert login_ok.json()["token"]
    assert login_ok.json()["user"]["id"] == reg_body["user"]["id"]

    # OAuth2 password flow (/auth/token) issues a Bearer access_token
    oauth_res = client.post(
        "/auth/token",
        data={"username": "student1@example.test", "password": "ExamStudent!2026"},
    )
    assert oauth_res.status_code == 200
    assert oauth_res.json()["token_type"] == "bearer"
    assert oauth_res.json()["access_token"]
    assert client.get("/projects", headers=auth_headers(oauth_res.json()["access_token"])).status_code == 200

    # Wrong password rejected with 401
    login_bad = client.post(
        "/auth/login",
        json={"email": "student1@example.test", "password": "WrongPassword!"},
    )
    assert login_bad.status_code == 401
    assert login_bad.json()["error"]["code"] == "UNAUTHORIZED"


def test_unauthorized_requests_rejected(client: TestClient) -> None:
    assert client.get("/projects").status_code == 401
    assert client.get("/tasks").status_code == 401
    assert client.post("/tasks", json={}).status_code == 401
    assert client.get("/tasks/nonexistent").status_code == 401
    assert client.get("/tasks", headers=auth_headers("not-a-valid-jwt")).status_code == 401

    # Expired token rejected
    expired_token = jwt.encode(
        {
            "sub": "u-expired",
            "email": "expired@example.test",
            "role": "member",
            "exp": int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp()),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    assert client.get("/tasks", headers=auth_headers(expired_token)).status_code == 401


def test_rest_projects_and_task_lifecycle_with_filters_and_persistence(client: TestClient) -> None:
    user1 = register_user(client, "Student One", "student1@example.test")
    headers = auth_headers(str(user1["token"]))

    # Seeded projects exist
    projects_res = client.get("/projects", headers=headers)
    assert projects_res.status_code == 200
    project_ids = [p["id"] for p in projects_res.json()]
    assert "p1" in project_ids
    assert "p2" in project_ids

    # Create a new project without id (auto-generated) and with explicit id
    new_proj = client.post(
        "/projects",
        headers=headers,
        json={"name": "Onboarding Portal", "description": "Intern onboarding"},
    )
    assert new_proj.status_code == 201
    created_project_id = new_proj.json()["id"]

    custom_proj = client.post(
        "/projects",
        headers=headers,
        json={"id": "p3", "name": "QA Automation", "description": "Sample project"},
    )
    assert custom_proj.status_code == 201
    assert custom_proj.json()["id"] == "p3"

    dup_proj = client.post(
        "/projects",
        headers=headers,
        json={"id": "p1", "name": "Duplicate ID", "description": "Should fail"},
    )
    assert dup_proj.status_code == 409

    # Create tasks
    t1_res = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Review login",
            "description": "Check form validation",
            "status": "PENDING",
            "priority": "HIGH",
            "dueDate": "2027-01-15",
            "projectId": created_project_id,
        },
    )
    assert t1_res.status_code == 201
    t1 = t1_res.json()
    assert t1["ownerId"] == user1["user"]["id"]
    assert t1["dueDate"] == "2027-01-15"

    t2_res = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Write API docs",
            "description": "",
            "status": "IN_PROGRESS",
            "priority": "MEDIUM",
            "dueDate": None,
            "projectId": "p1",
        },
    )
    assert t2_res.status_code == 201

    t3_res = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Check pagination",
            "description": "Verify limit and offset",
            "status": "PENDING",
            "priority": "LOW",
            "dueDate": None,
            "projectId": "p2",
        },
    )
    assert t3_res.status_code == 201

    # Filter by status
    pending_res = client.get("/tasks?status=PENDING&limit=10&offset=0", headers=headers)
    assert pending_res.status_code == 200
    assert len(pending_res.json()) == 2
    assert all(item["status"] == "PENDING" for item in pending_res.json())

    # Limit and offset
    page1 = client.get("/tasks?limit=1&offset=0", headers=headers)
    page2 = client.get("/tasks?limit=1&offset=1", headers=headers)
    assert page1.status_code == 200 and len(page1.json()) == 1
    assert page2.status_code == 200 and len(page2.json()) == 1
    assert page1.json()[0]["id"] != page2.json()[0]["id"]

    # Partial update: only status supplied
    put_res = client.put(
        f"/tasks/{t1['id']}",
        headers=headers,
        json={"status": "COMPLETED"},
    )
    assert put_res.status_code == 200
    updated = put_res.json()
    assert updated["status"] == "COMPLETED"
    assert updated["title"] == "Review login"
    assert updated["priority"] == "HIGH"
    assert updated["dueDate"] == "2027-01-15"

    # Detail fetch verifies persistence
    detail_res = client.get(f"/tasks/{t1['id']}", headers=headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["status"] == "COMPLETED"

    # Delete task returns 200 true and removes it
    del_res = client.delete(f"/tasks/{t1['id']}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json() is True
    assert client.get(f"/tasks/{t1['id']}", headers=headers).status_code == 404


def test_task_validation_errors(client: TestClient) -> None:
    user1 = register_user(client, "Student One", "student1@example.test")
    headers = auth_headers(str(user1["token"]))

    # Blank title rejected
    res_blank = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "   ",
            "status": "PENDING",
            "priority": "HIGH",
            "projectId": "p1",
        },
    )
    assert res_blank.status_code == 422

    # Invalid calendar date rejected
    res_date = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Bad Date",
            "status": "PENDING",
            "priority": "HIGH",
            "dueDate": "2026-02-30",
            "projectId": "p1",
        },
    )
    assert res_date.status_code == 422

    # Missing project rejected with 404
    res_proj = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Missing Project",
            "status": "PENDING",
            "priority": "HIGH",
            "projectId": "does-not-exist",
        },
    )
    assert res_proj.status_code == 404


def test_cross_user_ownership_enforcement(client: TestClient) -> None:
    user1 = register_user(client, "Student One", "student1@example.test")
    user2 = register_user(client, "Student Two", "student2@example.test")
    headers1 = auth_headers(str(user1["token"]))
    headers2 = auth_headers(str(user2["token"]))

    created = client.post(
        "/tasks",
        headers=headers1,
        json={
            "title": "Private Task",
            "description": "Only for Student One",
            "status": "PENDING",
            "priority": "HIGH",
            "dueDate": None,
            "projectId": "p1",
        },
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    # Student Two cannot list, view, modify, or delete Student One's task
    list2 = client.get("/tasks", headers=headers2)
    assert list2.status_code == 200
    assert list2.json() == []

    get2 = client.get(f"/tasks/{task_id}", headers=headers2)
    assert get2.status_code == 403
    assert get2.json()["error"]["code"] == "FORBIDDEN"

    put2 = client.put(f"/tasks/{task_id}", headers=headers2, json={"status": "COMPLETED"})
    assert put2.status_code == 403

    del2 = client.delete(f"/tasks/{task_id}", headers=headers2)
    assert del2.status_code == 403


def test_graphql_operations_auth_and_ownership(client: TestClient) -> None:
    # Unauthenticated GraphQL query returns standard GraphQL UNAUTHENTICATED error with HTTP 200
    unauth = client.post("/graphql", json={"query": "query { me { id name email role } }"})
    assert unauth.status_code == 200
    unauth_body = unauth.json()
    assert unauth_body["errors"][0]["extensions"]["code"] == "UNAUTHENTICATED"

    user1 = register_user(client, "Student One", "student1@example.test")
    user2 = register_user(client, "Student Two", "student2@example.test")
    headers1 = auth_headers(str(user1["token"]))
    headers2 = auth_headers(str(user2["token"]))

    # me & getProjects
    me_res = client.post(
        "/graphql",
        headers=headers1,
        json={"query": "query { me { id name email role } getProjects { id name description } }"},
    )
    assert me_res.status_code == 200
    me_data = me_res.json()["data"]
    assert me_data["me"]["email"] == "student1@example.test"
    assert len(me_data["getProjects"]) >= 2

    # createTask mutation
    create_res = client.post(
        "/graphql",
        headers=headers1,
        json={
            "query": """
                mutation Create($input: TaskInput!) {
                    createTask(input: $input) {
                        id title description status priority dueDate projectId ownerId createdAt updatedAt
                    }
                }
            """,
            "variables": {
                "input": {
                    "title": "GraphQL Task",
                    "description": "Created via Ariadne",
                    "status": "PENDING",
                    "priority": "HIGH",
                    "dueDate": "2027-02-01",
                    "projectId": "p1",
                }
            },
        },
    )
    assert create_res.status_code == 200
    created_task = create_res.json()["data"]["createTask"]
    assert created_task["ownerId"] == user1["user"]["id"]
    assert created_task["title"] == "GraphQL Task"

    # getTasks for user1 returns created task; user2 sees empty list
    tasks1_res = client.post(
        "/graphql",
        headers=headers1,
        json={
            "query": """
                query ($limit: Int, $offset: Int, $status: String) {
                    getTasks(limit: $limit, offset: $offset, status: $status) {
                        id title status ownerId
                    }
                }
            """,
            "variables": {"limit": 10, "offset": 0, "status": "PENDING"},
        },
    )
    assert tasks1_res.status_code == 200
    assert len(tasks1_res.json()["data"]["getTasks"]) == 1

    tasks2_res = client.post(
        "/graphql",
        headers=headers2,
        json={"query": "query { getTasks { id title } }"},
    )
    assert tasks2_res.status_code == 200
    assert tasks2_res.json()["data"]["getTasks"] == []

    # Task created via GraphQL is persisted and visible via REST
    rest_get = client.get(f"/tasks/{created_task['id']}", headers=headers1)
    assert rest_get.status_code == 200
    assert rest_get.json()["title"] == "GraphQL Task"

    # GraphQL createTask with invalid project returns HTTP 200 with GraphQL error
    bad_gql = client.post(
        "/graphql",
        headers=headers1,
        json={
            "query": """
                mutation Create($input: TaskInput!) {
                    createTask(input: $input) { id }
                }
            """,
            "variables": {
                "input": {
                    "title": "Bad Project",
                    "description": "",
                    "status": "PENDING",
                    "priority": "LOW",
                    "dueDate": None,
                    "projectId": "missing-project",
                }
            },
        },
    )
    assert bad_gql.status_code == 200
    assert bad_gql.json()["errors"][0]["extensions"]["code"] == "NOT_FOUND"


def test_partial_put_clears_due_date_and_persists_across_sessions(db_session) -> None:
    client, session_factory = db_session
    user = register_user(client, "Student One", "student1@example.test")
    headers = auth_headers(str(user["token"]))

    created = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Due date task",
            "description": "Initial",
            "status": "PENDING",
            "priority": "MEDIUM",
            "dueDate": "2027-03-10",
            "projectId": "p1",
        },
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    # Explicitly setting dueDate to null clears it without altering other fields
    cleared = client.put(f"/tasks/{task_id}", headers=headers, json={"dueDate": None})
    assert cleared.status_code == 200
    assert cleared.json()["dueDate"] is None
    assert cleared.json()["title"] == "Due date task"

    # Verify directly in a fresh database session
    from app.models import Task

    with session_factory() as fresh_db:
        persisted = fresh_db.get(Task, task_id)
        assert persisted is not None
        assert persisted.due_date is None
        assert persisted.title == "Due date task"

