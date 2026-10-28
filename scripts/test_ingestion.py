import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from backend.services.ingestion_service import ingestion_service
import json

def test_ingestion():
    print("Testing live NASA FIRMS satellite ingestion cycle...")
    status = ingestion_service.run_ingestion_cycle(source_name="VIIRS_NOAA21_NRT")
    print("\nIngestion Result Status:")
    print(json.dumps(status, indent=2))

if __name__ == "__main__":
    test_ingestion()
