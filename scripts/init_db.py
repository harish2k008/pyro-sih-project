import sys
from pathlib import Path

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from sqlalchemy import text
from backend.database import engine, Base
from backend.models import Hotspot, IngestionLog
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("pyro.init_db")

def init_and_migrate_db():
    logger.info("Initializing PYRO Database and migrating schema...")
    
    with engine.begin() as conn:
        # Create system_ingestion_logs if missing
        Base.metadata.create_all(bind=conn, tables=[IngestionLog.__table__])
        
        # Add new columns to hotspots table safely if it already exists
        columns_to_add = [
            ("country", "VARCHAR(100)"),
            ("country_code", "VARCHAR(10)"),
            ("continent", "VARCHAR(50)"),
            ("region", "VARCHAR(100)"),
            ("source", "VARCHAR(100) DEFAULT 'NASA FIRMS VIIRS NOAA-21 NRT'"),
            ("source_version", "VARCHAR(50) DEFAULT '2.0NRT'"),
            ("bright_ti5", "DOUBLE PRECISION"),
            ("risk_score", "DOUBLE PRECISION DEFAULT 0.0"),
            ("first_seen", "VARCHAR(30)"),
            ("last_seen", "VARCHAR(30)"),
            ("updated_at", "TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP")
        ]
        
        for col_name, col_type in columns_to_add:
            try:
                conn.execute(text(f"ALTER TABLE hotspots ADD COLUMN IF NOT EXISTS {col_name} {col_type};"))
                logger.info(f"Verified/added column '{col_name}' ({col_type})")
            except Exception as e:
                logger.warning(f"Column check for '{col_name}': {e}")
        
        # Create indexes
        indexes = [
            "CREATE INDEX IF NOT EXISTS ix_hotspots_country ON hotspots (country);",
            "CREATE INDEX IF NOT EXISTS ix_hotspots_country_code ON hotspots (country_code);",
            "CREATE INDEX IF NOT EXISTS ix_hotspots_continent ON hotspots (continent);",
            "CREATE INDEX IF NOT EXISTS ix_hotspots_frp ON hotspots (frp);",
            "CREATE INDEX IF NOT EXISTS ix_hotspots_satellite ON hotspots (satellite);",
            "CREATE INDEX IF NOT EXISTS ix_hotspots_created_at ON hotspots (created_at);",
            "CREATE INDEX IF NOT EXISTS ix_hotspots_country_continent ON hotspots (country_code, continent);"
        ]
        
        for idx_sql in indexes:
            try:
                conn.execute(text(idx_sql))
            except Exception as e:
                logger.warning(f"Index creation warning: {e}")
                
    logger.info("Database schema initialized and verified successfully!")

if __name__ == "__main__":
    init_and_migrate_db()
