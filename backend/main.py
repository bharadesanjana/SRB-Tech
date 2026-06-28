import logging
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from config.database import connect_to_mongo, close_mongo_connection
from config.settings import settings
from routes import auth, products, agent

# ── Logging ───────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("srbtech")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage app lifecycle: startup and shutdown."""
    logger.info("SRB Tech API starting up...")
    await connect_to_mongo()
    logger.info("MongoDB connected. Orchestrator ready: inventory / marketing / product / retail agents loaded.")
    yield
    logger.info("SRB Tech API shutting down.")
    await close_mongo_connection()


app = FastAPI(
    title="SRB Tech API",
    description="Smart Retail Business Technology — Backend API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(agent.router)


@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {
        "status": "ok",
        "message": "SRB Tech API is running 🚀",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/api/health", tags=["Health"])
async def health_check():
    """Detailed health check — returns agent registry and Gemini availability."""
    from services.gemini_service import is_available
    from agents.orchestrator_agent import get_agent_registry
    return {
        "status"          : "healthy",
        "database"        : "connected",
        "gemini_active"   : is_available(),
        "routing_mode"    : "gemini_classification" if is_available() else "keyword_fallback",
        "agents"          : [a["key"] for a in get_agent_registry()],
        "version"         : "1.0.0",
    }
