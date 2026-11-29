from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.services.errors import DomainError
from backend.database.session import init_db
from backend.routers import changes, products, versions


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Спецификации изделий", version="1.0.0", lifespan=lifespan, docs_url="/api/docs",
              redoc_url=None, openapi_url="/api/openapi.json", swagger_ui_oauth2_redirect_url=None)


@app.exception_handler(DomainError)
async def handle_domain_error(_request: Request, exc: DomainError):
    return JSONResponse({"detail": str(exc)}, status_code=exc.status)


api = APIRouter(prefix="/api")
api.include_router(products.router)
api.include_router(versions.router)
api.include_router(changes.router)
app.include_router(api)
frontend = Path(__file__).resolve().parents[1] / "frontend"
app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
