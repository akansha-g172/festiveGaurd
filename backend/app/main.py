from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.events import router as event_router

app = FastAPI(
    title="FestiveGuard API",
    description="Application reliability monitoring for festive-season traffic.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[["http://localhost:5173"]],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(event_router, prefix="/api/v1")