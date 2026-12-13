
from fastapi import FastAPI

from app.api.v1.endpoints.chat import router as chat_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="Banking knowledge assistant powered by Retrieval-Augmented Generation.",
    version=settings.app_version,
    debug=settings.debug,
)

app.include_router(
    chat_router,
    prefix="/api/v1",
    tags=["Chat"],
)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "application": settings.app_name,
        "status": "running",
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}
