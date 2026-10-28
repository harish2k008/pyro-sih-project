import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.config import settings
from backend.routers import system, geo, hotspots, analytics
from backend.services.ingestion_service import ingestion_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("pyro.api")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Start background ingestion scheduler
    logger.info("Initializing PYRO Thermal Intelligence Backend...")
    task = asyncio.create_task(ingestion_service.start_scheduler())
    ingestion_service._task = task
    yield
    # Shutdown: Stop background scheduler
    logger.info("Shutting down PYRO Ingestion Scheduler...")
    ingestion_service.stop_scheduler()

app = FastAPI(
    title="PYRO — Thermal Intelligence API",
    description="Global Real-Time Satellite Thermal Hotspot Intelligence Platform (NASA FIRMS)",
    version="2.0.0",
    lifespan=lifespan
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*", settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(system.router)
app.include_router(geo.router)
app.include_router(hotspots.router)
app.include_router(analytics.router)

@app.get("/")
def root():
    return {
        "platform": "PYRO — Thermal Intelligence",
        "description": "Global Real-Time / Near-Real-Time Satellite Thermal Hotspot Intelligence Platform",
        "satellite_sources": ["VIIRS NOAA-21 NRT", "VIIRS NOAA-20 NRT", "VIIRS Suomi-NPP NRT", "MODIS NRT"],
        "version": "2.0.0",
        "status": "online"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host=settings.API_HOST, port=settings.API_PORT, reload=True)
