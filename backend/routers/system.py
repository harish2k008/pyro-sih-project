from fastapi import APIRouter, BackgroundTasks
from backend.services.ingestion_service import ingestion_service
from backend.schemas import SystemStatusResponse

router = APIRouter(prefix="/api/system", tags=["System & Telemetry"])

@router.get("/status", response_model=SystemStatusResponse)
def get_system_status():
    """
    Returns real-time satellite data freshness, last NASA fetch, latest observation,
    and ingestion telemetry.
    """
    return ingestion_service.get_status()

@router.post("/refresh", response_model=SystemStatusResponse)
def trigger_refresh(background_tasks: BackgroundTasks):
    """
    Manually triggers an immediate background satellite ingestion cycle from NASA FIRMS.
    """
    background_tasks.add_task(ingestion_service.run_ingestion_cycle)
    status = ingestion_service.get_status()
    status["message"] = "Background satellite refresh triggered."
    return status
