# Intern Task Management — examination API contract

This is a proposed common interface for the two separate practicals. It defines inputs and outputs, not the assessed implementation. Agree on it before the exam. Base URL is http://127.0.0.1:8000 by default, GraphQL endpoint `/graphql`. REST responses are direct JSON (not wrapped). JSON keys use camelCase. IDs are strings. Dates use YYYY-MM-DD, timestamps ISO 8601 UTC. Content-Type: application/json. Protected requests require Authorization: Bearer TOKEN. Registration always creates a member. Login and registration return `{ "token": "...", "user": {"id":"...","name":"...","email":"...","role":"member"} }`. `admin` and `member` are the role strings. All registered users are members and can access only their own tasks. Creating tasks assigns ownership to the authenticated user. Projects are shared sample reference records; IDs are obtained from GET /projects or getProjects. A project may be created through REST. Status values: PENDING, IN_PROGRESS, COMPLETED. Priority values: LOW, MEDIUM, HIGH. Title: 1–120 non-whitespace characters; description max 1000. Due date optional (null allowed). On updates only supplied fields change. `limit` 1–100, offset >=0. 

| Method and route | Input | Success |
|---|---|---|
| GET /health | none | 200 {"status":"ok"} |
| POST /auth/register | name,email,password (8+ chars) | 201 auth payload |
| POST /auth/login | email,password | 200 auth payload |
| GET /projects | bearer | 200 array of projects |
| POST /projects | name,description (optional) | 201 project |
| GET /tasks?limit=20&offset=0&status=PENDING | bearer; filters optional | 200 array of tasks |
| GET /tasks/{id} | bearer | 200 task |
| POST /tasks | title,description,status,priority,dueDate,projectId | 201 task |
| PUT /tasks/{id} | any task input fields | 200 updated task |
| DELETE /tasks/{id} | bearer | 200 true |

REST failure: `{"error":{"code":"FORBIDDEN","message":"..."}}`. 400 invalid input, 401 missing/invalid token or credentials, 403 insufficient access, 404 missing resource, 409 duplicate email, 422 request validation. No password or hash returned. GraphQL errors follow standard `{ "errors": [{ "message": "...", "extensions": {"code":"UNAUTHENTICATED"} }] }` with HTTP 200 for execution errors. Use schema.graphql for operation and input definitions.

Example task: `{"id":"t1","title":"Review login","description":"Check form validation","status":"PENDING","priority":"HIGH","dueDate":"2027-01-15","projectId":"p1","ownerId":"u1","createdAt":"2026-12-01T00:00:00+00:00","updatedAt":"2026-12-01T00:00:00+00:00"}`.

Required GraphQL: me, getProjects, getTasks(limit, offset, status), createTask(input). Reuse the same REST login token. For GraphQL execution errors use standard errors with a useful message. All other operations from the original paper are outside the revised scope. Use the provided schema.graphql.

Example query: `query { me { id name email role } getTasks(limit: 10) { id title status } }`
Example mutation: `mutation Create($input: TaskInput!) { createTask(input: $input) { id title status } }`
