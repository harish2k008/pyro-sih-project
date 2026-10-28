# PYRO — Thermal Intelligence
### Global Real-Time / Near-Real-Time Satellite Thermal Hotspot Intelligence Platform

**PYRO** is an enterprise-grade global satellite intelligence system designed to continuously ingest, enrich, classify, and visualize active thermal hotspots and wildfires across the entire planet using real **NASA FIRMS** satellite data.

---

## 🌟 Key Architecture & Features

### 1. Real Satellite Data Pipeline (NASA FIRMS)
* **Zero synthetic data policy**: Real thermal detections from NASA FIRMS VIIRS NOAA-21 NRT, NOAA-20 NRT, Suomi-NPP NRT, and MODIS NRT.
* **Dual-source ingestion**:
  * If `NASA_MAP_KEY` is provided: Connects directly to NASA FIRMS Area API.
  * If key is absent or rate-limited: Seamlessly streams official NASA FIRMS Global 24h NRT Live feeds.
* **Strict Deduplication**: Automatic deduplication at both Python batch and PostgreSQL unique constraint `(latitude, longitude, acq_date, acq_time, satellite)` levels.
* **Configurable Polling**: Background asynchronous ingestion scheduler running every `LIVE_REFRESH_SECONDS=300` (5 minutes) with exponential backoff retry.

### 2. Live Data Freshness & Telemetry
* **Transparency status**:
  * `● LIVE MONITORING`: Current observations fresh within 3 hours.
  * `● DATA DELAYED`: Observations older than 3 hours due to satellite orbit pass timings.
  * `⚠ NASA DATA TEMPORARILY UNAVAILABLE`: Displaying cached telemetry if satellite downlink is interrupted.
* **Exact time tracking**: Displays latest satellite observation UTC time, last PYRO sync time, and exact data age in minutes/hours.
* Endpoint: `GET /api/system/status`.

### 3. Global Geographic Scope (Worldwide Coverage)
* Complete spherical coordinates: Latitude -90° to +90°, Longitude -180° to +180°.
* Drill-down: **World → Continent → Country → Region → Individual Anomaly**.
* **Sub-millisecond Reverse Geocoding**: Powered by Natural Earth 1:110m boundaries with Shapely `STRtree` spatial indexing over 177 sovereign nations and dependencies.
* Offshore snapping for coastal anomalies, marine gas flares, and offshore drilling platforms.

### 4. Machine Learning & Thermal Risk Engine
* **Trained Random Forest Classifier**: 97.8% validation accuracy across 5 distinct classes:
  1. `Forest/Natural` (Wildfires, timber burns)
  2. `Agricultural` (Stubble burning, crop residue)
  3. `Industrial` (Refineries, flare stacks, steel plants)
  4. `Mining` (Smelters, quarrying, tailing anomalies)
  5. `Other` (Urban, volcanic, miscellaneous)
* **Persistence & Recurrence Analysis**: Measures spatial and temporal repeatability of hotspots.
* **Composite Wildfire Risk Index**: Combines FRP (Fire Radiative Power), brightness temperature, confidence, and land-cover vulnerability into a 0–100 risk score (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).

### 5. Interactive Global Geospatial Dashboard
* Built with **React 19 + Vite + React-Leaflet + Leaflet**.
* **Basemaps**:
  * Satellite Imagery (Esri World Imagery)
  * Dark Matter (CartoDB)
  * OpenStreetMap (Street)
* Dynamic proportional marker scaling: Bubble radius scales with FRP ($MW$).
* Color-coded classification markers with hover inspection tooltips.
* **Telemetry Drawer**: Clicking any hotspot opens full sensor readings, probability distribution bars, pixel resolution, day/night pass, and geographic context.
* **Global Intelligence Analytics**: Modal presenting worldwide classification distribution, continental rankings, top 10 affected nations, and daily trendlines.

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| **Backend API** | FastAPI (Python 3.13), Uvicorn, Pydantic v2 |
| **Database** | PostgreSQL 18 with spatial indexing and GiST bounds |
| **ORM & Data** | SQLAlchemy 2.0, Psycopg2-binary, Pandas, NumPy |
| **Geospatial & GIS** | Shapely 2.0 (`STRtree`), Natural Earth 1:110m Admin-0 |
| **Machine Learning** | Scikit-Learn (Random Forest Classifier, Joblib) |
| **Frontend UI** | React 19, Vite 8, React-Leaflet 5, Leaflet 1.9 |
| **Satellite Data** | NASA FIRMS NRT (VIIRS NOAA-21 / NOAA-20 / SNPP / MODIS) |

---

## 🚀 Quick Start Guide

### 1. Prerequisites
* Python 3.10+
* PostgreSQL 14+ (database `pyro_db` created)
* Node.js 18+ and npm

### 2. Configuration (`.env`)
Create `.env` or edit the existing file:
```env
# Optional NASA FIRMS Key (leave blank for open global 24h stream)
NASA_MAP_KEY=

# Ingestion interval in seconds
LIVE_REFRESH_SECONDS=300

# PostgreSQL Connection URL
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/pyro_db

# API & Frontend settings
API_HOST=127.0.0.1
API_PORT=8000
FRONTEND_URL=http://localhost:5173
```

### 3. Initialize Database
```bash
python scripts/init_db.py
python scripts/backfill_geo.py
```

### 4. Start Backend Server
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
API Documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 5. Start Frontend Dashboard
```bash
cd frontend
npm run dev
```
Dashboard available at: [http://localhost:5173](http://localhost:5173)

---

## 📡 Key REST API Endpoints

* `GET /api/system/status`: Real-time satellite data freshness and ingestion telemetry.
* `POST /api/system/refresh`: Manually trigger an immediate NASA FIRMS synchronization.
* `GET /api/geo/hierarchy`: List of continents and all countries with active counts and bounds.
* `GET /api/hotspots`: Query hotspots with bounds, continent, country, class, min FRP, and date filters.
* `GET /api/hotspots/geojson`: Optimized GeoJSON Point FeatureCollection stream for map rendering.
* `GET /api/hotspots/{id}`: Detailed telemetry and ML probabilities for an individual hotspot.
* `GET /api/analytics/summary`: Aggregate counts, high FRP, classification breakdown, and top countries.
* `GET /api/analytics/timeline`: Daily trendline of thermal anomaly counts and average FRP.
