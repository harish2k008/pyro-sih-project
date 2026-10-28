import io
import time
import logging
import csv
from typing import List, Dict, Any, Optional
import requests
from backend.providers.base import SatelliteDataProvider
from backend.config import settings

logger = logging.getLogger("pyro.providers.firms")

NASA_OPEN_FEEDS = {
    "VIIRS_NOAA21_NRT": {
        "url": "https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-21-viirs-c2/csv/J2_VIIRS_C2_Global_24h.csv",
        "satellite": "NOAA-21",
        "instrument": "VIIRS",
        "label": "NASA FIRMS VIIRS NOAA-21 NRT"
    },
    "VIIRS_NOAA20_NRT": {
        "url": "https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_Global_24h.csv",
        "satellite": "NOAA-20",
        "instrument": "VIIRS",
        "label": "NASA FIRMS VIIRS NOAA-20 NRT"
    },
    "VIIRS_SNPP_NRT": {
        "url": "https://firms.modaps.eosdis.nasa.gov/data/active_fire/suomi-npp-viirs-c2/csv/SUOMI_VIIRS_C2_Global_24h.csv",
        "satellite": "SUOMI-NPP",
        "instrument": "VIIRS",
        "label": "NASA FIRMS VIIRS Suomi-NPP NRT"
    },
    "MODIS_NRT": {
        "url": "https://firms.modaps.eosdis.nasa.gov/data/active_fire/modis-c6.1/csv/MODIS_C6_1_Global_24h.csv",
        "satellite": "Terra/Aqua",
        "instrument": "MODIS",
        "label": "NASA FIRMS MODIS NRT"
    }
}

class NasaFirmsProvider(SatelliteDataProvider):
    def __init__(self, map_key: Optional[str] = None):
        self.map_key = map_key or settings.NASA_MAP_KEY
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "PYRO-Thermal-Intelligence/1.0 (NASA FIRMS Client)"
        })

    def get_provider_name(self) -> str:
        return "NASA FIRMS (Fire Information for Resource Management System)"

    def fetch_latest_observations(self, source_name: str = "VIIRS_NOAA21_NRT", limit: int = 2000) -> List[Dict[str, Any]]:
        """
        Retrieves real NASA FIRMS observations using streaming HTTP.
        Supports both Area API and Open Global 24h CSV Streams with exponential backoff.
        """
        source_meta = NASA_OPEN_FEEDS.get(source_name, NASA_OPEN_FEEDS["VIIRS_NOAA21_NRT"])
        
        if self.map_key and self.map_key.strip():
            url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{self.map_key.strip()}/{source_name}/world/1"
            mode = "Area API"
        else:
            url = source_meta["url"]
            mode = "Open Global 24h Stream"

        logger.info(f"Fetching real NASA FIRMS data via {mode} from: {url.split('?')[0]}")

        lines = []
        max_retries = 3
        backoff_seconds = 1.0

        for attempt in range(1, max_retries + 1):
            try:
                with self.session.get(url, stream=True, timeout=20) as resp:
                    if resp.status_code == 200:
                        for line in resp.iter_lines(decode_unicode=True):
                            if line:
                                lines.append(line)
                                if len(lines) >= (limit + 1):
                                    break
                        if lines:
                            break
                    else:
                        logger.warning(f"Attempt {attempt}: NASA FIRMS HTTP {resp.status_code}")
            except Exception as e:
                logger.warning(f"Attempt {attempt}: Network error: {e}")

            if attempt < max_retries:
                time.sleep(backoff_seconds)
                backoff_seconds *= 2.0

        if not lines or len(lines) < 2:
            logger.error("Failed to retrieve satellite observations from NASA FIRMS.")
            return []

        # Parse CSV lines
        records = []
        try:
            reader = csv.DictReader(lines)
            for row in reader:
                try:
                    lat = float(row.get("latitude"))
                    lon = float(row.get("longitude"))
                except (TypeError, ValueError):
                    continue

                acq_date = str(row.get("acq_date", "")).strip()
                acq_time = str(row.get("acq_time", "")).strip().zfill(4)

                brightness = None
                for b_key in ["bright_ti4", "brightness"]:
                    if b_key in row and row[b_key]:
                        try:
                            brightness = float(row[b_key])
                            break
                        except ValueError:
                            pass

                bright_ti5 = None
                for t_key in ["bright_ti5", "bright_t31"]:
                    if t_key in row and row[t_key]:
                        try:
                            bright_ti5 = float(row[t_key])
                            break
                        except ValueError:
                            pass

                frp = 0.0
                if "frp" in row and row["frp"]:
                    try:
                        frp = max(0.0, float(row["frp"]))
                    except ValueError:
                        frp = 0.0

                raw_conf = str(row.get("confidence", "nominal")).lower()
                conf_num = 80.0
                if raw_conf == "h" or raw_conf == "high":
                    conf_num = 95.0
                elif raw_conf == "l" or raw_conf == "low":
                    conf_num = 45.0
                elif raw_conf.isdigit():
                    conf_num = float(raw_conf)

                sat_val = row.get("satellite") or source_meta["satellite"]
                inst_val = row.get("instrument") or source_meta["instrument"]
                daynight = row.get("daynight", "D")

                scan = float(row.get("scan", 0.375)) if row.get("scan") else 0.375
                track = float(row.get("track", 0.375)) if row.get("track") else 0.375
                version = row.get("version", "2.0NRT")

                records.append({
                    "latitude": lat,
                    "longitude": lon,
                    "acq_date": acq_date,
                    "acq_time": acq_time,
                    "satellite": sat_val,
                    "instrument": inst_val,
                    "source": source_meta["label"],
                    "source_version": version,
                    "brightness": brightness,
                    "bright_t31": bright_ti5,
                    "bright_ti5": bright_ti5,
                    "frp": frp,
                    "confidence": raw_conf,
                    "confidence_numeric": conf_num,
                    "daynight": daynight,
                    "scan": scan,
                    "track": track
                })

            logger.info(f"Successfully streamed and parsed {len(records)} real satellite observations from NASA FIRMS.")
            return records

        except Exception as e:
            logger.error(f"Error parsing CSV lines: {e}", exc_info=True)
            return []

firms_provider = NasaFirmsProvider()
