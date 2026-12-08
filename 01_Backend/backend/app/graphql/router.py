from pathlib import Path

from ariadne import MutationType, QueryType, format_error, graphql_sync, load_schema_from_path, make_executable_schema
from ariadne.explorer import ExplorerGraphiQL
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse
from graphql import GraphQLError, GraphQLResolveInfo
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import AppError, get_user_from_header, project_service, task_service, user_to_dict

type_defs = load_schema_from_path(str(Path(__file__).with_name("schema.graphql")))
query = QueryType()
mutation = MutationType()
explorer_html = ExplorerGraphiQL().html(None)


def get_auth(info: GraphQLResolveInfo):
    request = info.context["request"]
    db = info.context["db"]
    user = get_user_from_header(request.headers.get("authorization"), db)
    return db, user


@query.field("me")
def resolve_me(_obj, info: GraphQLResolveInfo):
    _, user = get_auth(info)
    return user_to_dict(user)


@query.field("getProjects")
def resolve_get_projects(_obj, info: GraphQLResolveInfo):
    db, _ = get_auth(info)
    return project_service.list_projects(db)


@query.field("getTasks")
def resolve_get_tasks(_obj, info: GraphQLResolveInfo, limit: int = 20, offset: int = 0, status: str | None = None):
    db, user = get_auth(info)
    return task_service.list_tasks(db, owner_id=user.id, limit=limit, offset=offset, status=status)


@mutation.field("createTask")
def resolve_create_task(_obj, info: GraphQLResolveInfo, input: dict):
    db, user = get_auth(info)
    return task_service.create_task(db, owner_id=user.id, data=input)


def format_graphql_error(error: GraphQLError, debug: bool = False):
    formatted = format_error(error, debug)
    original = error.original_error
    if isinstance(original, AppError):
        code = "UNAUTHENTICATED" if original.status_code == 401 else original.code
        formatted["message"] = original.message
        formatted["extensions"] = {"code": code}
    return formatted


schema = make_executable_schema(type_defs, query, mutation)
router = APIRouter(tags=["graphql"])


@router.get("/graphql", include_in_schema=False)
def graphql_playground():
    return HTMLResponse(explorer_html)


@router.post("/graphql", include_in_schema=False)
async def graphql_endpoint(request: Request, db: Session = Depends(get_db)):
    try:
        payload = await request.json()
    except ValueError:
        return JSONResponse({"errors": [{"message": "Invalid JSON body"}]}, status_code=400)

    success, result = graphql_sync(
        schema,
        payload,
        context_value={"request": request, "db": db},
        error_formatter=format_graphql_error,
    )
    status_code = 200 if (success or "data" in result) else 400
    return JSONResponse(result, status_code=status_code)
