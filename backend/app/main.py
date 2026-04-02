"""Talent OS FastAPI application."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents.graphs.main_graph import close_graph, init_graph
from app.api.health import router as health_router
from app.api.v1.agents import router as agents_router
from app.api.v1.audit import router as audit_router
from app.api.v1.auth import router as auth_router
from app.api.v1.candidates import router as candidates_router
from app.api.v1.jobs import router as jobs_router
from app.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize resources on startup, clean up on shutdown."""
    logger.info("Talent OS starting up...")
    await init_graph()
    logger.info("LangGraph initialized")
    yield
    logger.info("Talent OS shutting down...")
    await close_graph()


app = FastAPI(
    title="Talent OS API",
    description="Super-agent HCM platform — Recruiter, Manager, Employee personas",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health_router)
app.include_router(auth_router, prefix="/v1")
app.include_router(agents_router, prefix="/v1")
app.include_router(jobs_router, prefix="/v1")
app.include_router(candidates_router, prefix="/v1")
app.include_router(audit_router, prefix="/v1")


@app.get("/")
async def root():
    return {"name": "Talent OS API", "version": "1.0.0", "docs": "/docs"}
