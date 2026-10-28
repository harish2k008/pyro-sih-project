from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional, List
from backend.database import get_db
from backend.schemas import (
    AnalyticsSummaryResponse, ClassificationBreakdown,
    ContinentalBreakdown, CountryBreakdown
)
from backend.routers.hotspots import build_hotspot_conditions

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Intelligence"])

@router.get("/summary", response_model=AnalyticsSummaryResponse)
def get_analytics_summary(
    continent: Optional[str] = Query(None),
    country_code: Optional[str] = Query(None),
    classification: Optional[str] = Query(None),
    min_frp: Optional[float] = Query(None),
    max_frp: Optional[float] = Query(None),
    daynight: Optional[str] = Query(None),
    date_filter: Optional[str] = Query("all"),
    db: Session = Depends(get_db)
):
    """
    Returns global aggregate thermal metrics, high FRP counts, persistence,
    and continental/country rankings matching the exact active map filters.
    """
    where_clause, params = build_hotspot_conditions(
        continent=continent,
        country_code=country_code,
        classification=classification,
        min_frp=min_frp,
        max_frp=max_frp,
        daynight=daynight,
        date_filter=date_filter
    )

    # 1. High level statistics
    agg_sql = text(f"""
        SELECT 
            count(*),
            count(*) FILTER (WHERE frp >= 50.0),
            count(*) FILTER (WHERE frp >= 10.0 AND frp < 50.0),
            count(*) FILTER (WHERE frp < 10.0),
            count(*) FILTER (WHERE persistence_score >= 0.5 OR persistent_flag = 1),
            coalesce(round(avg(frp)::numeric, 2), 0.0),
            coalesce(round(max(frp)::numeric, 2), 0.0),
            max(acq_date)
        FROM hotspots
        WHERE {where_clause};
    """)
    row = db.execute(agg_sql, params).fetchone()
    total_cnt = row[0] or 0
    high_frp = row[1] or 0
    med_frp = row[2] or 0
    low_frp = row[3] or 0
    persistent = row[4] or 0
    avg_frp = float(row[5] or 0.0)
    max_frp = float(row[6] or 0.0)
    max_date = row[7]

    # 2. Classification Breakdown
    class_sql = text(f"""
        SELECT 
            coalesce(predicted_class, 'Other') as cat,
            count(*) as cnt
        FROM hotspots
        WHERE {where_clause}
        GROUP BY predicted_class
        ORDER BY cnt DESC;
    """)
    class_rows = db.execute(class_sql, params).fetchall()
    class_breakdown = []
    for r in class_rows:
        pct = round((r[1] / max(total_cnt, 1)) * 100.0, 1)
        class_breakdown.append(ClassificationBreakdown(
            category=r[0],
            count=r[1],
            percentage=pct
        ))

    # 3. Continental Breakdown
    cont_sql = text(f"""
        SELECT 
            coalesce(continent, 'Unknown') as cont,
            count(*) as cnt,
            count(*) FILTER (WHERE frp >= 50.0) as high_cnt
        FROM hotspots
        WHERE {where_clause} AND continent IS NOT NULL AND continent != 'Unknown'
        GROUP BY continent
        ORDER BY cnt DESC;
    """)
    cont_rows = db.execute(cont_sql, params).fetchall()
    cont_breakdown = [
        ContinentalBreakdown(continent=r[0], count=r[1], high_frp_count=r[2])
        for r in cont_rows
    ]

    # 4. Top Countries
    top_country_sql = text(f"""
        SELECT 
            country,
            country_code,
            continent,
            count(*) as cnt,
            coalesce(round(avg(frp)::numeric, 2), 0.0) as avg_frp,
            coalesce(round(max(frp)::numeric, 2), 0.0) as max_frp
        FROM hotspots
        WHERE {where_clause} AND country IS NOT NULL AND country != 'Unknown'
        GROUP BY country, country_code, continent
        ORDER BY cnt DESC
        LIMIT 10;
    """)
    country_rows = db.execute(top_country_sql, params).fetchall()
    top_countries = [
        CountryBreakdown(
            country=r[0],
            country_code=r[1] or "",
            continent=r[2] or "Global",
            count=r[3],
            avg_frp=float(r[4]),
            max_frp=float(r[5])
        )
        for r in country_rows
    ]

    return AnalyticsSummaryResponse(
        total_hotspots=total_cnt,
        high_frp_count=high_frp,
        medium_frp_count=med_frp,
        low_frp_count=low_frp,
        persistent_count=persistent,
        avg_frp=avg_frp,
        max_frp=max_frp,
        latest_observation_time=max_date,
        classification_breakdown=class_breakdown,
        continental_breakdown=cont_breakdown,
        top_countries=top_countries
    )


@router.get("/timeline")
def get_timeline(
    days: int = Query(7, ge=1, le=30),
    continent: Optional[str] = Query(None),
    country_code: Optional[str] = Query(None),
    classification: Optional[str] = Query(None),
    min_frp: Optional[float] = Query(None),
    max_frp: Optional[float] = Query(None),
    daynight: Optional[str] = Query(None),
    date_filter: Optional[str] = Query("all"),
    db: Session = Depends(get_db)
):
    """Returns daily observation counts and average FRP intensity over time."""
    where_clause, params = build_hotspot_conditions(
        continent=continent,
        country_code=country_code,
        classification=classification,
        min_frp=min_frp,
        max_frp=max_frp,
        daynight=daynight,
        date_filter=date_filter
    )

    timeline_sql = text(f"""
        SELECT 
            acq_date,
            count(*) as count,
            coalesce(round(avg(frp)::numeric, 2), 0.0) as avg_frp,
            count(*) FILTER (WHERE frp >= 50.0) as high_frp_count
        FROM hotspots
        WHERE {where_clause} AND acq_date IS NOT NULL
        GROUP BY acq_date
        ORDER BY acq_date DESC
        LIMIT :days;
    """)
    days_int = int(days.default if hasattr(days, "default") else days)
    params["days"] = days_int
    rows = db.execute(timeline_sql, params).fetchall()

    timeline_data = [
        {
            "date": r[0],
            "count": r[1],
            "avg_frp": float(r[2]),
            "high_frp_count": r[3]
        }
        for r in reversed(rows)
    ]
    return {"timeline": timeline_data}
