import time
import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy import text
from backend.config import settings
from backend.database import SessionLocal, engine
from backend.providers.firms import firms_provider
from backend.services.geo_enrichment import geo_enrichment
from backend.services.landcover_service import landcover_service
from backend.services.ml_service import ml_service
from backend.services.persistence import persistence_service
from backend.models import IngestionLog
import psycopg2.extras

logger = logging.getLogger("pyro.ingestion_service")

class IngestionService:
    _instance: Optional["IngestionService"] = None

    def __init__(self):
        self.is_running = False
        self._task: Optional[asyncio.Task] = None
        self.current_status: Dict[str, Any] = {
            "status": "live",
            "source": "NASA FIRMS VIIRS NOAA-21 NRT",
            "last_successful_fetch": None,
            "latest_satellite_observation": None,
            "data_age_seconds": 0,
            "records_added": 0,
            "records_updated": 0,
            "records_skipped": 0,
            "total_records_in_db": 0,
            "demo_mode": settings.DEMO_MODE,
            "message": "Initialized"
        }
        self._init_db_stats()

    @classmethod
    def get_instance(cls) -> "IngestionService":
        if cls._instance is None:
            cls._instance = IngestionService()
        return cls._instance

    def _init_db_stats(self):
        try:
            with engine.connect() as conn:
                count = conn.execute(text("SELECT count(*) FROM hotspots;")).scalar() or 0
                max_date = conn.execute(text("SELECT max(acq_date) FROM hotspots;")).scalar()
                max_time = conn.execute(text("SELECT max(acq_time) FROM hotspots WHERE acq_date = :d;"), {"d": max_date}).scalar() if max_date else None
                
                self.current_status["total_records_in_db"] = count
                if max_date and max_time:
                    try:
                        time_clean = str(max_time).zfill(4)
                        latest_dt = datetime.strptime(f"{max_date} {time_clean[:2]}:{time_clean[2:]}", "%Y-%m-%d %H:%M")
                        latest_dt = latest_dt.replace(tzinfo=timezone.utc)
                        self.current_status["latest_satellite_observation"] = latest_dt.isoformat()
                        self.current_status["last_successful_fetch"] = datetime.now(timezone.utc).isoformat()
                        
                        age_sec = int((datetime.now(timezone.utc) - latest_dt).total_seconds())
                        self.current_status["data_age_seconds"] = max(0, age_sec)
                        self.current_status["status"] = "live" if age_sec <= 10800 else "delayed"
                    except Exception:
                        pass
        except Exception as e:
            logger.warning(f"Failed to query initial stats from db: {e}")

    def get_status(self) -> Dict[str, Any]:
        """Returns the real-time status and freshness of satellite data."""
        latest_str = self.current_status.get("latest_satellite_observation")
        if latest_str:
            try:
                latest_dt = datetime.fromisoformat(latest_str)
                age = int((datetime.now(timezone.utc) - latest_dt).total_seconds())
                self.current_status["data_age_seconds"] = max(0, age)
                if age > 10800:
                    self.current_status["status"] = "delayed"
            except Exception:
                pass
        return dict(self.current_status)

    def run_ingestion_cycle(self, source_name: str = "VIIRS_NOAA21_NRT", limit: int = 5000) -> Dict[str, Any]:
        """
        Executes a single live ingestion cycle:
        1. Fetch latest satellite observations from NASA FIRMS
        2. Deduplicate within incoming batch
        3. Enrich with Geographic info, Land cover, ML prediction, Risk score
        4. Bulk insert into PostgreSQL with ON CONFLICT DO NOTHING
        5. Update telemetry and status
        """
        t_start = time.time()
        logger.info(f"Starting live ingestion cycle from {source_name} (limit: {limit})...")
        
        self.current_status["status"] = "syncing"
        self.current_status["message"] = "Fetching latest observations from NASA FIRMS..."

        raw_observations = firms_provider.fetch_latest_observations(source_name=source_name, limit=limit)

        if not raw_observations:
            logger.warning("No observations returned from NASA FIRMS.")
            self.current_status["status"] = "unavailable"
            self.current_status["message"] = "NASA DATA TEMPORARILY UNAVAILABLE. Showing latest stored observations."
            self._log_ingestion_run(status="unavailable", added=0, skipped=0, error="Empty response from NASA FIRMS")
            return self.current_status

        # Deduplicate within batch
        seen_keys = set()
        unique_observations = []
        max_obs_dt = None

        for obs in raw_observations:
            key = (round(obs["latitude"], 4), round(obs["longitude"], 4), obs["acq_date"], obs["acq_time"], obs["satellite"])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            unique_observations.append(obs)

            try:
                d_str = obs["acq_date"]
                t_str = str(obs["acq_time"]).zfill(4)
                dt = datetime.strptime(f"{d_str} {t_str[:2]}:{t_str[2:]}", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
                if max_obs_dt is None or dt > max_obs_dt:
                    max_obs_dt = dt
            except Exception:
                pass

        logger.info(f"Batch received: {len(raw_observations)}, unique in batch: {len(unique_observations)}")

        # 1. Geographic enrichment
        for r in unique_observations:
            geo = geo_enrichment.resolve_location(r["latitude"], r["longitude"])
            r["country"] = geo["country"]
            r["country_code"] = geo["country_code"]
            r["continent"] = geo["continent"]
            r["region"] = geo["region"]
            r["land_cover_code"] = 40 if geo["country"] != "International Waters" else 80
            r["land_cover"] = landcover_service.get_class_name(r["land_cover_code"])

        # 2. ML Classification
        ml_results = ml_service.predict_batch(unique_observations)
        for r, ml_res in zip(unique_observations, ml_results):
            r["predicted_class"] = ml_res["predicted_class"]
            r["prediction_confidence"] = ml_res["prediction_confidence"]
            r["class_probabilities"] = ml_res["class_probabilities"]

        # 3. Persistence and Risk Scoring
        for r in unique_observations:
            r["persistence_score"] = 0.0
            risk_info = persistence_service.calculate_risk_score(r)
            r["risk_score"] = risk_info["risk_score"]
            r["risk_level"] = risk_info["risk_level"]

        # 4. Insert into PostgreSQL
        raw_conn = engine.raw_connection()
        added_count = 0
        skipped_count = 0

        try:
            with raw_conn.cursor() as cur:
                # Count before
                cur.execute("SELECT count(*) FROM hotspots;")
                count_before = cur.fetchone()[0]

                insert_query = """
                    INSERT INTO hotspots (
                        latitude, longitude, acq_date, acq_time, satellite, instrument,
                        source, source_version, data_source, brightness, bright_t31, bright_ti5,
                        frp, confidence, confidence_numeric, daynight, scan, track,
                        country, country_code, continent, region, land_cover, land_cover_code,
                        predicted_class, prediction_confidence, class_probabilities,
                        persistence_score, risk_score, risk_level, created_at, updated_at
                    ) VALUES %s
                    ON CONFLICT (latitude, longitude, acq_date, acq_time, satellite) DO NOTHING;
                """

                rows_to_insert = [
                    (
                        r["latitude"], r["longitude"], r["acq_date"], r["acq_time"], r["satellite"], r["instrument"],
                        r["source"], r.get("source_version", "2.0NRT"), r["source"], r.get("brightness"), r.get("bright_t31"), r.get("bright_ti5"),
                        r.get("frp", 0.0), r.get("confidence"), r.get("confidence_numeric", 80.0), r.get("daynight", "D"), r.get("scan", 0.375), r.get("track", 0.375),
                        r.get("country"), r.get("country_code"), r.get("continent"), r.get("region"), r.get("land_cover"), r.get("land_cover_code", 40),
                        r.get("predicted_class"), r.get("prediction_confidence", 0.0), psycopg2.extras.Json(r.get("class_probabilities", {})),
                        r.get("persistence_score", 0.0), r.get("risk_score", 0.0), r.get("risk_level", "LOW"),
                        datetime.utcnow(), datetime.utcnow()
                    )
                    for r in unique_observations
                ]

                psycopg2.extras.execute_values(cur, insert_query, rows_to_insert, page_size=2000)
                raw_conn.commit()

                cur.execute("SELECT count(*) FROM hotspots;")
                count_after = cur.fetchone()[0]

                added_count = count_after - count_before
                skipped_count = len(unique_observations) - added_count

                now_utc = datetime.now(timezone.utc)
                self.current_status["last_successful_fetch"] = now_utc.isoformat()
                if max_obs_dt:
                    self.current_status["latest_satellite_observation"] = max_obs_dt.isoformat()
                    age_seconds = int((now_utc - max_obs_dt).total_seconds())
                    self.current_status["data_age_seconds"] = max(0, age_seconds)
                    self.current_status["status"] = "live" if age_seconds <= 10800 else "delayed"

                self.current_status["records_added"] = added_count
                self.current_status["records_skipped"] = skipped_count
                self.current_status["total_records_in_db"] = count_after
                self.current_status["message"] = f"Synchronized successfully. {added_count} new satellite observations added."

                duration = time.time() - t_start
                self._log_ingestion_run(status=self.current_status["status"], added=added_count, skipped=skipped_count, duration=duration)
                logger.info(f"Ingestion cycle complete in {duration:.2f}s: +{added_count} added, {skipped_count} skipped duplicates. Total in DB: {count_after}")

        except Exception as e:
            logger.error(f"Error executing ingestion insert: {e}", exc_info=True)
            raw_conn.rollback()
            self.current_status["status"] = "error"
            self.current_status["message"] = f"Ingestion error: {str(e)}"
            self._log_ingestion_run(status="error", added=0, skipped=0, error=str(e))
        finally:
            raw_conn.close()

        return dict(self.current_status)

    def _log_ingestion_run(self, status: str, added: int = 0, skipped: int = 0, duration: float = 0.0, error: Optional[str] = None):
        try:
            with SessionLocal() as db:
                last_fetch = None
                latest_obs = None
                if self.current_status.get("last_successful_fetch"):
                    last_fetch = datetime.fromisoformat(self.current_status["last_successful_fetch"].replace("Z", "+00:00")).replace(tzinfo=None)
                if self.current_status.get("latest_satellite_observation"):
                    latest_obs = datetime.fromisoformat(self.current_status["latest_satellite_observation"].replace("Z", "+00:00")).replace(tzinfo=None)

                log_entry = IngestionLog(
                    status=status,
                    source=self.current_status.get("source", "NASA FIRMS"),
                    last_successful_fetch=last_fetch,
                    latest_satellite_observation=latest_obs,
                    data_age_seconds=self.current_status.get("data_age_seconds", 0),
                    records_added=added,
                    records_skipped=skipped,
                    duration_seconds=round(duration, 2),
                    error_message=error
                )
                db.add(log_entry)
                db.commit()
        except Exception as e:
            logger.warning(f"Failed to record IngestionLog: {e}")

    async def start_scheduler(self):
        """Asynchronous background scheduler running every LIVE_REFRESH_SECONDS."""
        self.is_running = True
        logger.info(f"PYRO Background Ingestion Scheduler started (interval: {settings.LIVE_REFRESH_SECONDS}s).")

        loop = asyncio.get_event_loop()
        try:
            await loop.run_in_executor(None, self.run_ingestion_cycle)
        except Exception as e:
            logger.error(f"Initial ingestion cycle error: {e}")

        while self.is_running:
            try:
                await asyncio.sleep(settings.LIVE_REFRESH_SECONDS)
                if not self.is_running:
                    break
                logger.info("Executing scheduled satellite ingestion cycle...")
                await loop.run_in_executor(None, self.run_ingestion_cycle)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Scheduler loop error: {e}")
                await asyncio.sleep(10)

    def stop_scheduler(self):
        self.is_running = False
        if self._task and not self._task.done():
            self._task.cancel()
        logger.info("PYRO Background Ingestion Scheduler stopped.")

ingestion_service = IngestionService.get_instance()
