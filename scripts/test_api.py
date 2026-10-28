import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from fastapi.testclient import TestClient
from backend.main import app

def test_api_endpoints():
    print("Testing PYRO Thermal Intelligence API Endpoints...")
    client = TestClient(app)

    # 1. Root
    r = client.get("/")
    assert r.status_code == 200, f"Root failed: {r.status_code}"
    print(f"[PASS] Root endpoint: {r.json()['platform']} (v{r.json()['version']})")

    # 2. System status
    r = client.get("/api/system/status")
    assert r.status_code == 200, f"System status failed: {r.status_code}"
    status_data = r.json()
    print(f"[PASS] System status: [{status_data['status'].upper()}] - {status_data['source']}")
    print(f"  Total records in DB: {status_data['total_records_in_db']:,}")
    print(f"  Latest observation: {status_data['latest_satellite_observation']}")
    print(f"  Data freshness age: {status_data['data_age_seconds']}s")

    # 3. Geo Hierarchy
    r = client.get("/api/geo/hierarchy")
    assert r.status_code == 200, f"Geo hierarchy failed: {r.status_code}"
    geo_data = r.json()
    print(f"[PASS] Geo hierarchy: {len(geo_data['continents'])} continents, {geo_data['total_countries']} countries")
    assert "Asia" in geo_data["continents"]
    assert "North America" in geo_data["continents"]
    assert "Africa" in geo_data["continents"]

    # 4. Hotspots GeoJSON Stream
    r = client.get("/api/hotspots/geojson?limit=100")
    assert r.status_code == 200, f"Hotspots GeoJSON failed: {r.status_code}"
    geojson_data = r.json()
    print(f"[PASS] Hotspots GeoJSON: {geojson_data['total_count']} features returned")
    if geojson_data['features']:
        first_feat = geojson_data['features'][0]
        print(f"  Sample Feature: {first_feat['properties']['country']} ({first_feat['properties']['continent']})")
        print(f"  Class: {first_feat['properties']['predicted_class']}, FRP: {first_feat['properties']['frp']} MW")
        sample_id = first_feat['properties']['id']

        # 5. Hotspot Detail
        r_det = client.get(f"/api/hotspots/{sample_id}")
        assert r_det.status_code == 200, f"Detail failed: {r_det.status_code}"
        det_data = r_det.json()
        print(f"[PASS] Hotspot #{sample_id} Detail: Risk: {det_data['risk_level']} ({det_data['risk_score']}/100), Conf: {det_data['prediction_confidence']}")

    # 6. Hotspots Filtered Query
    r = client.get("/api/hotspots?continent=Africa&limit=10")
    assert r.status_code == 200, f"Filter by continent failed: {r.status_code}"
    africa_data = r.json()
    print(f"[PASS] Hotspots filtered by continent 'Africa': {africa_data['total']:,} total matches")

    r_ind = client.get("/api/hotspots?country_code=IN&limit=5")
    assert r_ind.status_code == 200, f"Filter by India failed: {r_ind.status_code}"
    print(f"[PASS] Hotspots filtered by country 'India' (IN): {r_ind.json()['total']:,} total matches")

    r_us = client.get("/api/hotspots?country_code=US&limit=5")
    assert r_us.status_code == 200, f"Filter by USA failed: {r_us.status_code}"
    print(f"[PASS] Hotspots filtered by country 'USA' (US): {r_us.json()['total']:,} total matches")

    # 7. Analytics Summary
    r = client.get("/api/analytics/summary")
    assert r.status_code == 200, f"Analytics failed: {r.status_code}"
    ana_data = r.json()
    print(f"[PASS] Analytics Summary:")
    print(f"  Total Hotspots: {ana_data['total_hotspots']:,}")
    print(f"  High FRP (>50MW): {ana_data['high_frp_count']:,}")
    print(f"  Persistent Hotspots: {ana_data['persistent_count']:,}")
    print(f"  Average FRP: {ana_data['avg_frp']} MW, Max FRP: {ana_data['max_frp']} MW")
    print(f"  Classification breakdown: {[c['category'] + ': ' + str(c['percentage']) + '%' for c in ana_data['classification_breakdown']]}")
    print(f"  Top 3 Countries: {[c['country'] + ' (' + str(c['count']) + ')' for c in ana_data['top_countries'][:3]]}")

    # 8. Timeline
    r = client.get("/api/analytics/timeline?days=7")
    assert r.status_code == 200, f"Timeline failed: {r.status_code}"
    tl_data = r.json()
    print(f"[PASS] Timeline: {len(tl_data['timeline'])} daily periods returned")

    print("\n=======================================================")
    print("ALL API ENDPOINT VERIFICATION TESTS PASSED SUCCESSFULLY!")
    print("=======================================================")

if __name__ == "__main__":
    test_api_endpoints()
