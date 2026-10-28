from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class HotspotBase(BaseModel):
    id: int
    latitude: float
    longitude: float
    acq_date: str
    acq_time: str
    satellite: str
    instrument: Optional[str] = "VIIRS"
    confidence: Optional[str] = None
    confidence_numeric: Optional[float] = 80.0
    brightness: Optional[float] = None
    bright_t31: Optional[float] = None
    bright_ti5: Optional[float] = None
    frp: Optional[float] = 0.0
    daynight: Optional[str] = None
    scan: Optional[float] = None
    track: Optional[float] = None
    source: Optional[str] = "NASA FIRMS"
    source_version: Optional[str] = "2.0NRT"

    # Geographic enrichment
    country: Optional[str] = None
    country_code: Optional[str] = None
    continent: Optional[str] = None
    region: Optional[str] = None

    # Land cover & context
    land_cover: Optional[str] = None
    land_cover_code: Optional[int] = 40
    osm_context: Optional[str] = None

    # ML & Persistence
    predicted_class: Optional[str] = "Other"
    prediction_confidence: Optional[float] = 0.0
    class_probabilities: Optional[Dict[str, float]] = None
    persistence_score: Optional[float] = 0.0
    risk_score: Optional[float] = 0.0
    risk_level: Optional[str] = "LOW"
    first_seen: Optional[str] = None
    last_seen: Optional[str] = None

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class HotspotResponse(HotspotBase):
    pass


class HotspotListResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[HotspotResponse]


class GeoJSONGeometry(BaseModel):
    type: str = "Point"
    coordinates: List[float]  # [longitude, latitude]


class GeoJSONFeature(BaseModel):
    type: str = "Feature"
    id: int
    geometry: GeoJSONGeometry
    properties: Dict[str, Any]


class HotspotGeoJSONCollection(BaseModel):
    type: str = "FeatureCollection"
    features: List[GeoJSONFeature]
    total_count: int


class SystemStatusResponse(BaseModel):
    status: str                         # 'live', 'delayed', 'unavailable', 'syncing'
    source: str                         # 'NASA FIRMS VIIRS NOAA-21 NRT'
    last_successful_fetch: Optional[str] = None
    latest_satellite_observation: Optional[str] = None
    data_age_seconds: int = 0
    records_added: int = 0
    records_updated: int = 0
    records_skipped: int = 0
    total_records_in_db: int = 0
    demo_mode: bool = False
    message: Optional[str] = None


class ClassificationBreakdown(BaseModel):
    category: str
    count: int
    percentage: float


class ContinentalBreakdown(BaseModel):
    continent: str
    count: int
    high_frp_count: int


class CountryBreakdown(BaseModel):
    country: str
    country_code: str
    continent: str
    count: int
    avg_frp: float
    max_frp: float


class AnalyticsSummaryResponse(BaseModel):
    total_hotspots: int
    high_frp_count: int              # FRP > 50 MW
    medium_frp_count: int            # 10 <= FRP <= 50 MW
    low_frp_count: int               # FRP < 10 MW
    persistent_count: int            # persistence_score >= 0.5
    avg_frp: float
    max_frp: float
    latest_observation_time: Optional[str]
    classification_breakdown: List[ClassificationBreakdown]
    continental_breakdown: List[ContinentalBreakdown]
    top_countries: List[CountryBreakdown]


class CountryItem(BaseModel):
    name: str
    code: str
    continent: str
    hotspot_count: int
    bounds: Optional[List[float]] = None  # [min_lon, min_lat, max_lon, max_lat]


class GeoHierarchyResponse(BaseModel):
    continents: List[str]
    countries: List[CountryItem]
    total_countries: int
