from sqlalchemy import (
    Column, Integer, Float, String, DateTime, JSON,
    Index, UniqueConstraint, func
)
from backend.database import Base
from datetime import datetime

class Hotspot(Base):
    __tablename__ = "hotspots"

    id = Column(Integer, primary_key=True, index=True)
    
    # Coordinates
    latitude = Column(Float, nullable=False, index=True)
    longitude = Column(Float, nullable=False, index=True)

    # Acquisition temporal attributes
    acq_date = Column(String(20), nullable=False, index=True)   # YYYY-MM-DD
    acq_time = Column(String(10), nullable=False)               # HHMM (UTC)
    acquisition_date = Column(String(20), nullable=True)        # Alias for legacy compatibility
    acquisition_time = Column(String(10), nullable=True)        # Alias for legacy compatibility

    # Satellite & Instrument
    satellite = Column(String(50), nullable=False, index=True)  # e.g., 'NOAA-21', 'NOAA-20', 'SUOMI-NPP', 'MODIS'
    instrument = Column(String(50), default="VIIRS")           # 'VIIRS', 'MODIS'
    source = Column(String(100), default="NASA FIRMS VIIRS NOAA-21 NRT")
    source_version = Column(String(50), default="2.0NRT")
    data_source = Column(String(100), default="NASA FIRMS VIIRS NOAA-21 NRT")

    # Thermal measurements
    brightness = Column(Float, nullable=True)                   # Channel 4 brightness temp (Kelvin)
    bright_t31 = Column(Float, nullable=True)                   # Channel 5 brightness temp (Kelvin)
    bright_ti5 = Column(Float, nullable=True)                   # Alias for VIIRS I-5 channel
    frp = Column(Float, nullable=True, index=True)              # Fire Radiative Power (MW)
    confidence = Column(String(20), nullable=True)              # 'nominal', 'high', 'low' or percentage
    confidence_numeric = Column(Float, default=80.0)            # 0.0 - 100.0 numeric confidence
    daynight = Column(String(5), nullable=True)                 # 'D' or 'N'
    day_night = Column(String(5), nullable=True)                # Alias
    scan = Column(Float, nullable=True)                         # Scan pixel size (km)
    track = Column(Float, nullable=True)                        # Track pixel size (km)

    # Geographic Enrichment (Global Coverage)
    country = Column(String(100), nullable=True, index=True)
    country_code = Column(String(10), nullable=True, index=True)# ISO 3166-1 alpha-2 (e.g., 'US', 'IN', 'BR')
    continent = Column(String(50), nullable=True, index=True)   # 'Asia', 'Europe', 'North America', etc.
    region = Column(String(100), nullable=True)                 # Subregion (e.g., 'Southern Asia')

    # Land Cover & OSM Context
    land_cover = Column(String(100), nullable=True)             # e.g. 'Cropland', 'Tree cover'
    land_cover_code = Column(Integer, default=40)               # ESA WorldCover class code
    osm_context = Column(String(255), nullable=True)
    nearest_feature = Column(String(255), nullable=True)
    distance_to_feature = Column(Float, default=99999.0)
    osm_industrial = Column(Integer, default=0)
    osm_mining = Column(Integer, default=0)
    osm_agriculture = Column(Integer, default=0)
    osm_forest = Column(Integer, default=0)
    osm_waste = Column(Integer, default=0)
    osm_energy = Column(Integer, default=0)
    osm_urban = Column(Integer, default=0)
    distance_industrial_m = Column(Float, default=99999.0)
    distance_mining_m = Column(Float, default=99999.0)
    distance_agriculture_m = Column(Float, default=99999.0)
    distance_forest_m = Column(Float, default=99999.0)

    # ML Classification & Persistence
    predicted_class = Column(String(50), nullable=True, index=True) # Agricultural, Forest/Natural, Industrial, Mining, Other
    prediction_confidence = Column(Float, default=0.0)
    class_probabilities = Column(JSON, nullable=True)
    thermal_source_type = Column(String(50), nullable=True)
    
    # Recurrence & Risk Scores
    persistent_flag = Column(Integer, default=0)
    persistence_score = Column(Float, default=0.0)              # 0.0 to 1.0
    risk_score = Column(Float, default=0.0)                     # 0.0 to 100.0
    risk_level = Column(String(20), default="LOW")              # 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
    nearby_detection_count = Column(Integer, default=1)
    first_seen = Column(String(30), nullable=True)
    last_seen = Column(String(30), nullable=True)
    first_detected = Column(String(30), nullable=True)          # Alias
    last_detected = Column(String(30), nullable=True)           # Alias

    # System Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("latitude", "longitude", "acq_date", "acq_time", "satellite", name="unique_hotspot"),
        Index("ix_hotspots_lat_lon", "latitude", "longitude"),
        Index("ix_hotspots_country_continent", "country_code", "continent"),
    )


class IngestionLog(Base):
    __tablename__ = "system_ingestion_logs"

    id = Column(Integer, primary_key=True, index=True)
    status = Column(String(30), nullable=False)                 # 'live', 'delayed', 'unavailable', 'error'
    source = Column(String(100), nullable=False)                # Provider name
    last_successful_fetch = Column(DateTime, nullable=True)
    latest_satellite_observation = Column(DateTime, nullable=True)
    data_age_seconds = Column(Integer, default=0)
    records_added = Column(Integer, default=0)
    records_updated = Column(Integer, default=0)
    records_skipped = Column(Integer, default=0)
    duration_seconds = Column(Float, default=0.0)
    error_message = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
