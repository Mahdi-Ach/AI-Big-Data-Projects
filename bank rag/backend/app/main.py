from fastapi import FastAPI

from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    description=("A banking knowledge assistant powered by Retrieval-Augmented Generation."),
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)


@app.get("/", tags=["Health"])
async def root() -> dict[str, str]:
    return {
        "message": settings.APP_NAME + " API",
        "status": "running",
    }


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
    }
