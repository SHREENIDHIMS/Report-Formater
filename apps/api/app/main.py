from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import account, projects, templates, uploads
from app.core.config import get_settings
from app.core.errors import install_error_handling

settings = get_settings()

app = FastAPI(
    title="VTU Report Studio API",
    version="0.1.0",
    description="Student-first VTU project report formatting API",
)

install_error_handling(app)
# Added last so it wraps everything, including error responses.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "If-Match"],
    expose_headers=["X-Request-ID"],
)

app.include_router(account.router, prefix="/api/v1")
app.include_router(projects.router, prefix="/api/v1")
app.include_router(uploads.router, prefix="/api/v1")
app.include_router(templates.router, prefix="/api/v1")


@app.get("/api/v1/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "vtu-report-studio-api"}
