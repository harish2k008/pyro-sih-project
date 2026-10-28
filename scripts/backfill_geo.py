import sys
import time
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from backend.database import engine
from backend.services.geo_enrichment import geo_enrichment
import psycopg2.extras
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("pyro.backfill_geo")

def backfill_geo(batch_size: int = 25000):
    logger.info("Starting high-speed global geographic enrichment backfill...")
    
    raw_conn = engine.raw_connection()
    try:
        with raw_conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM hotspots WHERE country IS NULL;")
            count_res = cur.fetchone()[0]
            logger.info(f"Records pending geographic enrichment: {count_res}")

            if count_res == 0:
                logger.info("All records already enriched!")
                return

            total_processed = 0
            t_start = time.time()

            while True:
                cur.execute(f"SELECT id, latitude, longitude FROM hotspots WHERE country IS NULL LIMIT {batch_size};")
                rows = cur.fetchall()
                if not rows:
                    break

                updates = []
                for row_id, lat, lon in rows:
                    info = geo_enrichment.resolve_location(lat, lon)
                    updates.append((
                        row_id,
                        info["country"],
                        info["country_code"],
                        info["continent"],
                        info["region"]
                    ))

                # Ultra fast batch update using VALUES table
                update_query = """
                    UPDATE hotspots AS h
                    SET country = v.country,
                        country_code = v.country_code,
                        continent = v.continent,
                        region = v.region,
                        updated_at = CURRENT_TIMESTAMP
                    FROM (VALUES %s) AS v(id, country, country_code, continent, region)
                    WHERE h.id = v.id;
                """
                psycopg2.extras.execute_values(cur, update_query, updates, template="(%s, %s, %s, %s, %s)", page_size=5000)
                raw_conn.commit()

                total_processed += len(updates)
                elapsed = time.time() - t_start
                rate = total_processed / max(elapsed, 0.001)
                logger.info(f"Enriched {total_processed}/{count_res} records ({rate:.0f} records/sec)...")

            logger.info(f"Backfill complete! Total updated: {total_processed} in {time.time() - t_start:.2f}s")

    except Exception as e:
        logger.error(f"Backfill error: {e}", exc_info=True)
        raw_conn.rollback()
    finally:
        raw_conn.close()

if __name__ == "__main__":
    backfill_geo()
