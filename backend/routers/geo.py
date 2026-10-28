from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Dict, Any
from backend.database import get_db
from backend.services.geo_enrichment import geo_enrichment
from backend.schemas import GeoHierarchyResponse, CountryItem

router = APIRouter(prefix="/api/geo", tags=["Geographic Context"])

@router.get("/hierarchy", response_model=GeoHierarchyResponse)
def get_geo_hierarchy(db: Session = Depends(get_db)):
    """
    Returns list of continents and all countries with their active hotspot counts and spatial bounds.
    Consistently aggregated by normalized country identity.
    """
    continents = geo_enrichment.get_all_continents()

    # Query hotspot counts from database
    country_counts_query = text("""
        SELECT country, country_code, continent, count(*) as count
        FROM hotspots
        WHERE country IS NOT NULL AND country != 'Unknown' AND country != 'International Waters'
        GROUP BY country, country_code, continent
        ORDER BY count DESC;
    """)
    rows = db.execute(country_counts_query).fetchall()

    # Aggregate by normalized country code
    aggregated: Dict[str, Dict[str, Any]] = {}

    for r in rows:
        raw_name, raw_code, raw_cont, cnt = r[0], r[1], r[2], r[3]
        norm = geo_enrichment.normalize_country(raw_code or raw_name)
        if norm:
            code = norm["country_code"]
            name = norm["country"]
            cont = norm["continent"] or raw_cont or "Global"
            bounds = norm.get("bounds")
        else:
            code = (raw_code or raw_name)[:2].upper()
            name = raw_name
            cont = raw_cont or "Global"
            bounds = None

        if code not in aggregated:
            aggregated[code] = {
                "name": name,
                "code": code,
                "continent": cont,
                "hotspot_count": 0,
                "bounds": bounds
            }
        aggregated[code]["hotspot_count"] += cnt

    # Add any countries from Natural Earth that currently have 0 detections
    for c_info in geo_enrichment.unique_countries:
        code = c_info["country_code"]
        if code and code not in aggregated:
            aggregated[code] = {
                "name": c_info["country"],
                "code": code,
                "continent": c_info["continent"],
                "hotspot_count": 0,
                "bounds": c_info.get("bounds")
            }

    country_items = [
        CountryItem(
            name=data["name"],
            code=data["code"],
            continent=data["continent"],
            hotspot_count=data["hotspot_count"],
            bounds=data["bounds"]
        )
        for data in aggregated.values()
    ]

    # Sort countries alphabetically by name
    country_items.sort(key=lambda x: x.name)

    return GeoHierarchyResponse(
        continents=continents,
        countries=country_items,
        total_countries=len(country_items)
    )

@router.get("/countries/{country_code}/bounds")
def get_country_bounds(country_code: str):
    """Returns bounding box [min_lon, min_lat, max_lon, max_lat] for smooth map zooming."""
    bounds = geo_enrichment.get_country_bounds(country_code)
    return {"country_code": country_code, "bounds": bounds}
