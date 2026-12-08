# Backend practical — 4 hours / 100 marks

## Before the exam
Read Question_Paper_Backend_4_Hours.docx. The supplied frontend is a verification client only. You must create your own Python backend. Install Python, Git, required packages and start the examiner-provided PostgreSQL service before the timer starts. SQLite is allowed only if approved for all candidates. Obtain the actual database URL from the examiner; no live database credentials are bundled.

## Start and connect
1. Create your backend in a separate project directory. Implement the REST and GraphQL interface in API_Contract.md and schema.graphql.
2. Start your API on http://127.0.0.1:8000 (for example, `python -m uvicorn app.main:app --port 8000` if your application module is app.main).
3. Enable CORS for http://127.0.0.1:5500. Open Frontend_Client and double-click Start_Client.bat. Or run `c` from that directory.
4. Open http://127.0.0.1:5500. REST URL = http://127.0.0.1:8000; GraphQL URL = http://127.0.0.1:8000/graphql. Click Check REST health.

## Login credentials (create these in your own backend first)
| Name | Email | Password |
|---|---|---|
| Student One | student1@example.test | ExamStudent!2026 |
| Student Two | student2@example.test | ExamStudent!2026 |

Enter name/email/password, click Register in the client, then sign out and log in again. There is no prebuilt backend or pre-existing account in this package. You may also seed accounts yourself; passwords must be hashed. Raw sample data is provided, not implementation.

## Verify your features
- Sign in as Student One. In REST mode create a project, load projects, create a task, load tasks and select it; edit status and delete. Record the task ID before deleting for ownership tests.
- With a task still owned by Student One, sign out and register/login as Student Two. Try to read or update Student One's task by ID. Access must be rejected. Test without token.
- Sign in again, switch Task list / create mode to GraphQL. Load projects, clear the task form, create a task and load tasks; click GraphQL me. Login, edit/delete/status/detail always use REST even when GraphQL mode is selected. Use the request/response viewer to check which API was called.
- Restart your API and verify stored data persists. Run your automated tests. Submit the source, README and evidence listed in the paper.

## Troubleshooting
Connection failure: confirm API is running, URLs/ports match and CORS allows the client origin. 401: sign in again. 403: check ownership. 404: check the path or task ID. GraphQL errors: compare the supplied schema and variables. If Python launcher `py` is unavailable, run the Python command above manually.
