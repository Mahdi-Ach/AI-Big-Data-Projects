
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as chat_router
from app.api.auth_routes import router as auth_router


app = FastAPI(
    title="Banking Knowledge Assistant",
    description="Assistant bancaire basé sur une architecture RAG.",
    version="1.0.0"
)

# Autoriser le frontend Next.js à communiquer avec FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth_router)
app.include_router(chat_router)
