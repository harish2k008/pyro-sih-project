import React, { useState, useEffect, useCallback } from "react";
import Navbar from "./components/Navbar";
import FreshnessBanner from "./components/FreshnessBanner";
import FilterSidebar from "./components/FilterSidebar";
import MapView from "./components/MapView";
import HotspotModal from "./components/HotspotModal";
import AnalyticsPanel from "./components/AnalyticsPanel";
import {
  fetchSystemStatus,
  triggerRefresh,
  fetchGeoHierarchy,
  fetchHotspotsGeoJSON,
  fetchHotspotDetail,
  fetchAnalyticsSummary
} from "./api";
import "./styles/App.css";

export default function App() {
  const [systemStatus, setSystemStatus] = useState(null);
  const [geoHierarchy, setGeoHierarchy] = useState(null);
  const [analyticsSummary, setAnalyticsSummary] = useState(null);
  const [hotspotsGeoJSON, setHotspotsGeoJSON] = useState({ type: "FeatureCollection", features: [], total_count: 0 });
  const [selectedHotspot, setSelectedHotspot] = useState(null);
  const [selectedCountryBounds, setSelectedCountryBounds] = useState(null);
  
  const [filters, setFilters] = useState({
    continent: "Global",
    country_code: "ALL",
    date_filter: "all",
    classification: ["Forest/Natural", "Agricultural", "Industrial", "Mining", "Other"],
    min_frp: 0,
    daynight: "ALL"
  });

  const [isLoading, setIsLoading] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [showAnalytics, setShowAnalytics] = useState(false);

  // 1. Initial Load: System Status & Geo Hierarchy
  useEffect(() => {
    const loadInitialMeta = async () => {
      try {
        const [status, geo] = await Promise.all([
          fetchSystemStatus(),
          fetchGeoHierarchy()
        ]);
        setSystemStatus(status);
        setGeoHierarchy(geo);
      } catch (err) {
        console.error("Error loading initial platform metadata:", err);
      }
    };
    loadInitialMeta();

    // Background polling for freshness status every 15s
    const statusInterval = setInterval(async () => {
      try {
        const status = await fetchSystemStatus();
        setSystemStatus(status);
      } catch (e) {
        console.debug("Status poll error:", e);
      }
    }, 15000);

    return () => clearInterval(statusInterval);
  }, []);

  // 2. Load Hotspots & Analytics when filters change
  const loadHotspotData = useCallback(async () => {
    setIsLoading(true);
    try {
      const [geojson, analytics] = await Promise.all([
        fetchHotspotsGeoJSON(filters),
        fetchAnalyticsSummary(filters)
      ]);
      setHotspotsGeoJSON(geojson);
      setAnalyticsSummary(analytics);
    } catch (err) {
      console.error("Error fetching hotspot data:", err);
    } finally {
      setIsLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadHotspotData();
  }, [loadHotspotData]);

  // 3. Country bounds tracking for camera zoom
  useEffect(() => {
    if (filters.country_code && filters.country_code !== "ALL" && geoHierarchy?.countries) {
      const matched = geoHierarchy.countries.find(
        (c) => c.code === filters.country_code || c.name === filters.country_code
      );
      if (matched && matched.bounds) {
        setSelectedCountryBounds(matched.bounds);
      } else {
        setSelectedCountryBounds(null);
      }
    } else {
      setSelectedCountryBounds(null);
    }
  }, [filters.country_code, geoHierarchy]);

  // 4. Hotspot Selection Handler
  const handleSelectHotspot = async (id) => {
    try {
      const detail = await fetchHotspotDetail(id);
      setSelectedHotspot(detail);
    } catch (err) {
      console.error("Error loading hotspot detail:", err);
    }
  };

  // 5. Force Refresh NASA Data
  const handleRefresh = async () => {
    setIsRefreshing(true);
    try {
      const res = await triggerRefresh();
      setSystemStatus(res);
      // Wait 3s then reload data
      setTimeout(() => {
        loadHotspotData();
        setIsRefreshing(false);
      }, 3000);
    } catch (err) {
      console.error("Refresh error:", err);
      setIsRefreshing(false);
    }
  };

  return (
    <div className="pyro-app">
      {/* Top Navigation & Status Bar */}
      <Navbar
        systemStatus={systemStatus}
        onRefresh={handleRefresh}
        isRefreshing={isRefreshing}
        onToggleAnalytics={() => setShowAnalytics(!showAnalytics)}
        showAnalytics={showAnalytics}
      />

      {/* Real-time Data Freshness Banner */}
      <FreshnessBanner systemStatus={systemStatus} />

      {/* Main Workspace: Sidebar & Global Map */}
      <main className="pyro-workspace">
        <FilterSidebar
          filters={filters}
          onFilterChange={setFilters}
          geoHierarchy={geoHierarchy}
          analyticsSummary={analyticsSummary}
          totalHotspotsCount={hotspotsGeoJSON?.features?.length || 0}
          isLoading={isLoading}
        />

        <MapView
          hotspotsGeoJSON={hotspotsGeoJSON}
          selectedCountryBounds={selectedCountryBounds}
          continent={filters.continent}
          onSelectHotspot={handleSelectHotspot}
          selectedHotspotId={selectedHotspot?.id}
          isLoading={isLoading}
        />

        {/* Hotspot Telemetry Inspection Drawer */}
        {selectedHotspot && (
          <HotspotModal
            hotspot={selectedHotspot}
            onClose={() => setSelectedHotspot(null)}
          />
        )}
      </main>

      {/* Global Analytics Report Modal */}
      {showAnalytics && (
        <AnalyticsPanel
          analytics={analyticsSummary}
          onClose={() => setShowAnalytics(false)}
        />
      )}
    </div>
  );
}
