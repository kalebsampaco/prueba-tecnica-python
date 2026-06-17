import os

from fastapi import FastAPI

from app.api.routers.backoffice import router as backoffice_router
from app.api.routers.public import router as public_router
from app.core.errors import register_exception_handlers
from app.domain.enums import FormType
from app.repositories.in_memory import (InMemoryFormRepository,
                                        InMemorySubmissionRepository)
from app.repositories.sqlite import (SQLiteFormRepository,
                                     SQLiteSubmissionRepository)
from app.seed import build_seed_form
from app.services.forms import FormService
from app.services.submissions import SubmissionService


def create_app(storage_backend: str | None = None, sqlite_path: str | None = None) -> FastAPI:
    selected_backend = (storage_backend or os.getenv("STORAGE_BACKEND", "memory")).strip().lower()
    selected_sqlite_path = sqlite_path or os.getenv("SQLITE_PATH", "data/feedback.db")

    app = FastAPI(
        title="Flexible Multi-Language Feedback Form System",
        version="1.0.0",
        description="FastAPI + Pydantic implementation with selectable in-memory or SQLite repositories.",
    )

    if selected_backend == "sqlite":
        form_repository = SQLiteFormRepository(selected_sqlite_path)
        submission_repository = SQLiteSubmissionRepository(selected_sqlite_path)
    else:
        form_repository = InMemoryFormRepository()
        submission_repository = InMemorySubmissionRepository()

    seed_form = build_seed_form()
    if form_repository.get(seed_form.form_id, seed_form.version) is None:
        form_repository.create(seed_form)
        form_repository.set_active(seed_form.form_id, seed_form.version)

    app.state.form_service = FormService(form_repository)
    app.state.submission_service = SubmissionService(form_repository, submission_repository)
    app.state.storage_backend = selected_backend
    app.state.sqlite_path = selected_sqlite_path

    register_exception_handlers(app)

    app.include_router(backoffice_router)
    app.include_router(public_router)

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "storage_backend": app.state.storage_backend,
            "sqlite_path": app.state.sqlite_path if app.state.storage_backend == "sqlite" else None,
        }

    @app.get("/v1/public/form-types")
    def list_form_types() -> dict:
        return {"items": [item.value for item in FormType]}

    return app


app = create_app()
