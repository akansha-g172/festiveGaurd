from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.events import router as event_router
from app.services.event_service import initialize_database
from app.api.dashboard import router as dashboard_router
from app.api.incidents import router as incidents_router
from app.api.projects import router as projects_router
from app.api.replay import router as replay_router
from app.api.diagnostics import router as diagnostics_router

app = FastAPI(
    title="FestiveGuard API",
    description="Application reliability monitoring for festive-season traffic.",
    version="0.1.0",
)

@app.on_event("startup")
def startup():
    initialize_database()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173",
    "http://127.0.0.1:5173",],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "message": "Welcome to FestiveGuard API",
        "status": "running",
        "version": "0.1.0"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}

app.include_router(event_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(incidents_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
app.include_router(replay_router, prefix="/api/v1")
app.include_router(diagnostics_router, prefix="/api/v1")