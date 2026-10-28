from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional, List, Tuple, Dict, Any
from backend.database import get_db
from backend.models import Hotspot
from backend.schemas import (
    HotspotResponse, HotspotListResponse,
    HotspotGeoJSONCollection, GeoJSONFeature, GeoJSONGeometry
)
from backend.services.geo_enrichment import geo_enrichment
import logging

logger = logging.getLogger("pyro.routers.hotspots")
router = APIRouter(prefix="/api/hotspots", tags=["Hotspots"])

ALL_CLASSES = {"Forest/Natural", "Agricultural", "Industrial", "Mining", "Other"}

def build_hotspot_conditions(
    bbox: Optional[str] = None,
    continent: Optional[str] = None,
    country_code: Optional[str] = None,
    classification: Optional[str] = None,
    min_frp: Optional[float] = None,
    max_frp: Optional[float] = None,
    daynight: Optional[str] = None,
    satellite: Optional[str] = None,
    date_filter: Optional[str] = None
) -> Tuple[str, Dict[str, Any]]:
    """
    Constructs unified SQL WHERE clause and parameter dictionary.
    Ensures identical filtering across GeoJSON streaming, list queries, and analytics.
    """
    # Sanitize types in case called directly as a Python function without FastAPI
    def _clean_str(val):
        return str(val) if isinstance(val, str) else None

    def _clean_float(val):
        return float(val) if isinstance(val, (int, float)) else None

    bbox = _clean_str(bbox)
    continent = _clean_str(continent)
    country_code = _clean_str(country_code)
    classification = _clean_str(classification)
    min_frp = _clean_float(min_frp)
    max_frp = _clean_float(max_frp)
    daynight = _clean_str(daynight)
    satellite = _clean_str(satellite)
    date_filter = _clean_str(date_filter)

    conditions = ["1=1"]
    params: Dict[str, Any] = {}

    # 1. Bounding Box
    if bbox:
        try:
            min_lon, min_lat, max_lon, max_lat = map(float, bbox.split(","))
            conditions.append(
                "longitude >= :min_lon AND longitude <= :max_lon AND latitude >= :min_lat AND latitude <= :max_lat"
            )
            params.update({"min_lon": min_lon, "min_lat": min_lat, "max_lon": max_lon, "max_lat": max_lat})
        except Exception as e:
            logger.debug(f"Invalid bbox string: {bbox}, error: {e}")

    # 2. Continent
    if continent and continent.strip().lower() not in ["global", "all", ""]:
        conditions.append("LOWER(continent) = LOWER(:continent)")
        params["continent"] = continent.strip()

    # 3. Country Normalization (Handles 'IN', 'IND', 'India', 'india', etc.)
    if country_code and country_code.strip().lower() not in ["all", "global", ""]:
        raw_code = country_code.strip()
        norm = geo_enrichment.normalize_country(raw_code)
        if norm:
            norm_code = norm["country_code"]
            norm_name = norm["country"]
            aliases = [a.upper() for a in norm.get("aliases", []) if a]
            if norm_code not in aliases:
                aliases.append(norm_code)
            if norm_name.upper() not in aliases:
                aliases.append(norm_name.upper())

            conditions.append("""(
                UPPER(country_code) = UPPER(:norm_code)
                OR UPPER(country) = UPPER(:norm_name)
                OR country_code = ANY(:country_aliases)
                OR UPPER(country) = ANY(:country_aliases)
            )""")
            params["norm_code"] = norm_code
            params["norm_name"] = norm_name
            params["country_aliases"] = aliases
        else:
            # Fallback direct match
            conditions.append("(UPPER(country_code) = UPPER(:raw_code) OR UPPER(country) = UPPER(:raw_code))")
            params["raw_code"] = raw_code

    # 4. Classification
    if classification and classification.strip().lower() not in ["all", ""]:
        requested = {c.strip() for c in classification.split(",") if c.strip()}
        
        # Only apply class filter if it restricts the default full set
        if requested and not requested.issuperset(ALL_CLASSES):
            expanded_classes = set(requested)
            if "Agricultural" in requested:
                expanded_classes.add("Agricultural Fire")
            if "Forest/Natural" in requested:
                expanded_classes.add("Natural/Forest Fire")
            if "Mining" in requested:
                expanded_classes.add("Possible Mining Thermal Source")
            if "Other" in requested:
                expanded_classes.add("Other/Unknown")
                conditions.append("(predicted_class = ANY(:classes) OR predicted_class IS NULL OR predicted_class = '')")
            else:
                conditions.append("predicted_class = ANY(:classes)")
            params["classes"] = list(expanded_classes)

    # 5. FRP Intensity Thresholds
    if min_frp is not None and min_frp > 0:
        conditions.append("frp >= :min_frp")
        params["min_frp"] = min_frp

    if max_frp is not None and max_frp > 0:
        conditions.append("frp <= :max_frp")
        params["max_frp"] = max_frp

    # 6. Day / Night Orbit Pass
    if daynight and daynight.strip().upper() in ["D", "N"]:
        conditions.append("UPPER(daynight) = :daynight")
        params["daynight"] = daynight.strip().upper()

    # 7. Satellite
    if satellite and satellite.strip().lower() not in ["all", ""]:
        conditions.append("LOWER(satellite) LIKE LOWER(:satellite)")
        params["satellite"] = f"%{satellite.strip()}%"

    # 8. Date Range
    if date_filter and date_filter != "all":
        if date_filter == "24h":
            conditions.append("acq_date >= (SELECT max(acq_date) FROM hotspots)")
        elif date_filter == "48h":
            conditions.append("acq_date >= to_char((SELECT max(to_date(acq_date, 'YYYY-MM-DD')) - INTERVAL '1 day' FROM hotspots), 'YYYY-MM-DD')")
        elif date_filter == "7d":
            conditions.append("acq_date >= to_char((SELECT max(to_date(acq_date, 'YYYY-MM-DD')) - INTERVAL '6 days' FROM hotspots), 'YYYY-MM-DD')")

    where_clause = " AND ".join(conditions)
    return where_clause, params


@router.get("", response_model=HotspotListResponse)
def get_hotspots(
    bbox: Optional[str] = Query(None, description="min_lon,min_lat,max_lon,max_lat"),
    continent: Optional[str] = Query(None),
    country_code: Optional[str] = Query(None),
    classification: Optional[str] = Query(None),
    min_frp: Optional[float] = Query(None),
    max_frp: Optional[float] = Query(None),
    daynight: Optional[str] = Query(None),
    satellite: Optional[str] = Query(None),
    date_filter: Optional[str] = Query("all", description="24h, 48h, 7d, all"),
    page: int = Query(1, ge=1),
    limit: int = Query(100, ge=1, le=2000),
    db: Session = Depends(get_db)
):
    """
    Search and filter global satellite hotspots with multi-criteria filtering.
    """
    where_clause, params = build_hotspot_conditions(
        bbox=bbox,
        continent=continent,
        country_code=country_code,
        classification=classification,
        min_frp=min_frp,
        max_frp=max_frp,
        daynight=daynight,
        satellite=satellite,
        date_filter=date_filter
    )

    page_int = int(page.default if hasattr(page, "default") else page)
    limit_int = int(limit.default if hasattr(limit, "default") else limit)
    offset = (page_int - 1) * limit_int
    count_sql = text(f"SELECT count(*) FROM hotspots WHERE {where_clause};")
    total = db.execute(count_sql, params).scalar() or 0

    query_sql = text(f"""
        SELECT * FROM hotspots
        WHERE {where_clause}
        ORDER BY acq_date DESC, acq_time DESC, frp DESC
        LIMIT :limit OFFSET :offset;
    """)
    params["limit"] = limit_int
    params["offset"] = offset

    result = db.execute(query_sql, params).mappings().all()
    items = [HotspotResponse.model_validate(dict(r)) for r in result]

    logger.info(f"get_hotspots: continent='{continent}', country='{country_code}' -> matched {total} records")
    return HotspotListResponse(total=total, page=page_int, limit=limit_int, items=items)


@router.get("/geojson", response_model=HotspotGeoJSONCollection)
def get_hotspots_geojson(
    bbox: Optional[str] = Query(None),
    continent: Optional[str] = Query(None),
    country_code: Optional[str] = Query(None),
    classification: Optional[str] = Query(None),
    min_frp: Optional[float] = Query(None),
    max_frp: Optional[float] = Query(None),
    daynight: Optional[str] = Query(None),
    satellite: Optional[str] = Query(None),
    date_filter: Optional[str] = Query("all"),
    limit: int = Query(5000, ge=1, le=15000),
    db: Session = Depends(get_db)
):
    """
    High performance GeoJSON stream optimized for Leaflet map markers and heatmap.
    Supports complete filter parity with the list endpoint.
    """
    where_clause, params = build_hotspot_conditions(
        bbox=bbox,
        continent=continent,
        country_code=country_code,
        classification=classification,
        min_frp=min_frp,
        max_frp=max_frp,
        daynight=daynight,
        satellite=satellite,
        date_filter=date_filter
    )

    limit_int = int(limit.default if hasattr(limit, "default") else limit)
    params["limit"] = limit_int

    query_sql = text(f"""
        SELECT id, latitude, longitude, frp, brightness, acq_date, acq_time,
               satellite, confidence, predicted_class, prediction_confidence,
               persistence_score, risk_score, risk_level, country, country_code, continent
        FROM hotspots
        WHERE {where_clause}
        ORDER BY frp DESC
        LIMIT :limit;
    """)

    rows = db.execute(query_sql, params).fetchall()

    features = []
    for r in rows:
        features.append(GeoJSONFeature(
            type="Feature",
            id=r[0],
            geometry=GeoJSONGeometry(type="Point", coordinates=[float(r[2]), float(r[1])]),
            properties={
                "id": r[0],
                "lat": float(r[1]),
                "lon": float(r[2]),
                "frp": float(r[3] or 0.0),
                "brightness": float(r[4] or 0.0),
                "acq_date": str(r[5] or ""),
                "acq_time": str(r[6] or ""),
                "satellite": str(r[7] or ""),
                "confidence": str(r[8] or ""),
                "predicted_class": str(r[9] or "Other"),
                "confidence_score": float(r[10] or 0.0),
                "persistence_score": float(r[11] or 0.0),
                "risk_score": float(r[12] or 0.0),
                "risk_level": str(r[13] or "LOW"),
                "country": str(r[14] or ""),
                "country_code": str(r[15] or ""),
                "continent": str(r[16] or "")
            }
        ))

    logger.info(
        f"get_hotspots_geojson: continent='{continent}', country='{country_code}', "
        f"date={date_filter}, daynight={daynight} -> returned {len(features)} features"
    )

    return HotspotGeoJSONCollection(
        type="FeatureCollection",
        features=features,
        total_count=len(features)
    )


@router.get("/{hotspot_id}", response_model=HotspotResponse)
def get_hotspot_by_id(hotspot_id: int, db: Session = Depends(get_db)):
    """
    Returns full telemetry and context for an individual thermal hotspot observation.
    """
    hotspot = db.query(Hotspot).filter(Hotspot.id == hotspot_id).first()
    if not hotspot:
        raise HTTPException(status_code=404, detail="Hotspot observation not found")
    return hotspot
