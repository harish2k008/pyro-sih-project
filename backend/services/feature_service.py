import math
from datetime import datetime
from typing import Dict, Any, List
import pandas as pd

MODEL_FEATURE_NAMES = [
    'brightness',
    'background_temp',
    'thermal_difference',
    'frp',
    'frp_brightness_ratio',
    'confidence_numeric',
    'latitude',
    'longitude',
    'abs_latitude',
    'abs_longitude',
    'month',
    'day_of_year',
    'day_of_week',
    'acq_hour',
    'nearby_detection_count',
    'persistent_flag',
    'land_cover_code',
    'osm_industrial',
    'osm_mining',
    'osm_agriculture',
    'osm_forest',
    'osm_waste',
    'osm_energy',
    'osm_urban',
    'distance_industrial_m',
    'distance_mining_m',
    'distance_agriculture_m',
    'distance_forest_m',
    'distance_waste_m',
    'distance_energy_m'
]

def build_features(hotspot: Dict[str, Any]) -> Dict[str, float]:
    """Construct standardized dictionary of 30 features matching the trained model."""
    lat = float(hotspot.get("latitude") or 0.0)
    lon = float(hotspot.get("longitude") or 0.0)

    brightness = float(hotspot.get("brightness") or 315.0)
    bg_temp = float(hotspot.get("bright_t31") or hotspot.get("bright_ti5") or (brightness - 22.0))
    thermal_diff = max(0.0, brightness - bg_temp)
    frp = max(0.0, float(hotspot.get("frp") or 0.0))
    ratio = (frp / brightness) if brightness > 0 else 0.0

    conf_num = float(hotspot.get("confidence_numeric") or 80.0)

    date_str = str(hotspot.get("acq_date") or datetime.utcnow().strftime("%Y-%m-%d"))
    try:
        dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
        month = dt.month
        day_of_year = dt.timetuple().tm_yday
        day_of_week = dt.weekday()
    except Exception:
        month = 9
        day_of_year = 260
        day_of_week = 3

    time_str = str(hotspot.get("acq_time") or "1200").zfill(4)
    try:
        acq_hour = int(time_str[:2])
    except Exception:
        acq_hour = 12

    land_cover_code = int(hotspot.get("land_cover_code") or 40)
    osm_ind = int(hotspot.get("osm_industrial") or 0)
    osm_mine = int(hotspot.get("osm_mining") or 0)
    osm_ag = int(hotspot.get("osm_agriculture") or (1 if land_cover_code == 40 else 0))
    osm_for = int(hotspot.get("osm_forest") or (1 if land_cover_code == 10 else 0))
    osm_waste = int(hotspot.get("osm_waste") or 0)
    osm_energy = int(hotspot.get("osm_energy") or 0)
    osm_urban = int(hotspot.get("osm_urban") or (1 if land_cover_code == 50 else 0))

    dist_ind = float(hotspot.get("distance_industrial_m") or (250.0 if osm_ind else 99999.0))
    dist_mine = float(hotspot.get("distance_mining_m") or (250.0 if osm_mine else 99999.0))
    dist_ag = float(hotspot.get("distance_agriculture_m") or (250.0 if osm_ag else 99999.0))
    dist_for = float(hotspot.get("distance_forest_m") or (250.0 if osm_for else 99999.0))
    dist_waste = float(hotspot.get("distance_waste_m") or 99999.0)
    dist_energy = float(hotspot.get("distance_energy_m") or 99999.0)

    persistent_flag = int(hotspot.get("persistent_flag") or 0)
    nearby_count = int(hotspot.get("nearby_detection_count") or 1)

    return {
        'brightness': brightness,
        'background_temp': bg_temp,
        'thermal_difference': thermal_diff,
        'frp': frp,
        'frp_brightness_ratio': ratio,
        'confidence_numeric': conf_num,
        'latitude': lat,
        'longitude': lon,
        'abs_latitude': abs(lat),
        'abs_longitude': abs(lon),
        'month': month,
        'day_of_year': day_of_year,
        'day_of_week': day_of_week,
        'acq_hour': acq_hour,
        'nearby_detection_count': nearby_count,
        'persistent_flag': persistent_flag,
        'land_cover_code': land_cover_code,
        'osm_industrial': osm_ind,
        'osm_mining': osm_mine,
        'osm_agriculture': osm_ag,
        'osm_forest': osm_for,
        'osm_waste': osm_waste,
        'osm_energy': osm_energy,
        'osm_urban': osm_urban,
        'distance_industrial_m': dist_ind,
        'distance_mining_m': dist_mine,
        'distance_agriculture_m': dist_ag,
        'distance_forest_m': dist_for,
        'distance_waste_m': dist_waste,
        'distance_energy_m': dist_energy
    }

def build_feature_dataframe(hotspots: List[Dict[str, Any]]) -> pd.DataFrame:
    feature_rows = [build_features(h) for h in hotspots]
    df = pd.DataFrame(feature_rows)
    return df[MODEL_FEATURE_NAMES]
