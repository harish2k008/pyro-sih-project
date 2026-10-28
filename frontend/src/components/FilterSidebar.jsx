import React from "react";
import { GlobeIcon, ClockIcon, LayersIcon, FlameIcon, SunIcon, MoonIcon, FilterIcon } from "./Icons";

const CLASSIFICATIONS = [
  { id: "Forest/Natural", label: "Forest / Wildfire", color: "#dc2626" },
  { id: "Agricultural", label: "Agricultural Burn", color: "#16a34a" },
  { id: "Industrial", label: "Industrial / Flare", color: "#9333ea" },
  { id: "Mining", label: "Mining / Smelter", color: "#d97706" },
  { id: "Other", label: "Other / Urban", color: "#0284c7" }
];

export default function FilterSidebar({
  filters,
  onFilterChange,
  geoHierarchy,
  analyticsSummary,
  totalHotspotsCount,
  isLoading
}) {
  const continents = geoHierarchy?.continents || [
    "Global", "Asia", "Europe", "Africa", "North America", "South America", "Oceania", "Antarctica"
  ];

  // Filter countries by current continent if selected
  const availableCountries = (geoHierarchy?.countries || []).filter((c) => {
    if (filters.continent && filters.continent !== "Global") {
      return c.continent.toLowerCase() === filters.continent.toLowerCase();
    }
    return true;
  });

  const handleClassToggle = (clsId) => {
    const current = filters.classification || [];
    let updated;
    if (current.includes(clsId)) {
      updated = current.filter((c) => c !== clsId);
    } else {
      updated = [...current, clsId];
    }
    onFilterChange({ ...filters, classification: updated });
  };

  const handleSelectAllClasses = () => {
    onFilterChange({
      ...filters,
      classification: CLASSIFICATIONS.map((c) => c.id)
    });
  };

  const handleClearClasses = () => {
    onFilterChange({
      ...filters,
      classification: []
    });
  };

  return (
    <aside className="pyro-sidebar">
      {/* Geographic Scope */}
      <div className="sidebar-section">
        <h3 className="section-title">
          <GlobeIcon size={15} color="#475569" />
          <span>GEOGRAPHIC SCOPE</span>
        </h3>

        {/* Continent Select */}
        <div className="filter-group">
          <label className="filter-label">CONTINENT</label>
          <select
            className="filter-select"
            value={filters.continent || "Global"}
            onChange={(e) => {
              const cont = e.target.value;
              onFilterChange({
                ...filters,
                continent: cont,
                country_code: "ALL"
              });
            }}
          >
            {continents.map((c) => (
              <option key={c} value={c}>
                {c.toUpperCase()}
              </option>
            ))}
          </select>
        </div>

        {/* Country Select */}
        <div className="filter-group">
          <label className="filter-label">
            COUNTRY / TERRITORY ({availableCountries.length})
          </label>
          <select
            className="filter-select"
            value={filters.country_code || "ALL"}
            onChange={(e) => {
              onFilterChange({
                ...filters,
                country_code: e.target.value
              });
            }}
          >
            <option value="ALL">ALL COUNTRIES</option>
            {availableCountries.map((c) => (
              <option key={`${c.code}-${c.name}`} value={c.code || c.name}>
                {c.name} {c.hotspot_count > 0 ? `(${c.hotspot_count.toLocaleString()})` : ""}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="sidebar-divider"></div>

      {/* Temporal Window */}
      <div className="sidebar-section">
        <h3 className="section-title">
          <ClockIcon size={15} color="#475569" />
          <span>OBSERVATION TIME</span>
        </h3>
        <div className="segmented-control">
          {[
            { id: "all", label: "All" },
            { id: "7d", label: "7 Days" },
            { id: "48h", label: "48 Hours" },
            { id: "24h", label: "24 Hours" }
          ].map((t) => (
            <button
              key={t.id}
              className={`segment-btn ${filters.date_filter === t.id ? "active" : ""}`}
              onClick={() => onFilterChange({ ...filters, date_filter: t.id })}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      <div className="sidebar-divider"></div>

      {/* ML Classification */}
      <div className="sidebar-section">
        <div className="section-title-row">
          <h3 className="section-title">
            <LayersIcon size={15} color="#475569" />
            <span>CLASSIFICATION</span>
          </h3>
          <div className="quick-actions">
            <button className="btn-link" onClick={handleSelectAllClasses}>All</button>
            <span className="dot-sep">·</span>
            <button className="btn-link" onClick={handleClearClasses}>Clear</button>
          </div>
        </div>

        <div className="checkbox-list">
          {CLASSIFICATIONS.map((c) => {
            const isChecked = (filters.classification || []).includes(c.id);
            return (
              <label key={c.id} className="checkbox-item">
                <input
                  type="checkbox"
                  checked={isChecked}
                  onChange={() => handleClassToggle(c.id)}
                />
                <span
                  className="color-pill"
                  style={{ backgroundColor: c.color }}
                ></span>
                <span className="checkbox-label">{c.label}</span>
              </label>
            );
          })}
        </div>
      </div>

      <div className="sidebar-divider"></div>

      {/* FRP Intensity Slider */}
      <div className="sidebar-section">
        <div className="section-title-row">
          <h3 className="section-title">
            <FlameIcon size={15} color="#475569" />
            <span>MINIMUM FRP</span>
          </h3>
          <span className="frp-badge">
            {filters.min_frp > 0 ? `≥ ${filters.min_frp} MW` : "ALL"}
          </span>
        </div>

        <input
          type="range"
          className="filter-slider"
          min="0"
          max="100"
          step="5"
          value={filters.min_frp || 0}
          onChange={(e) =>
            onFilterChange({ ...filters, min_frp: parseFloat(e.target.value) })
          }
        />

        <div className="frp-presets">
          <button
            className={`preset-chip ${!filters.min_frp ? "active" : ""}`}
            onClick={() => onFilterChange({ ...filters, min_frp: 0 })}
          >
            All
          </button>
          <button
            className={`preset-chip ${filters.min_frp === 20 ? "active" : ""}`}
            onClick={() => onFilterChange({ ...filters, min_frp: 20 })}
          >
            &gt; 20 MW
          </button>
          <button
            className={`preset-chip ${filters.min_frp === 50 ? "active" : ""}`}
            onClick={() => onFilterChange({ ...filters, min_frp: 50 })}
          >
            &gt; 50 MW (High)
          </button>
        </div>
      </div>

      <div className="sidebar-divider"></div>

      {/* Day / Night Filter */}
      <div className="sidebar-section">
        <h3 className="section-title">
          <FilterIcon size={15} color="#475569" />
          <span>ORBIT PASS</span>
        </h3>
        <div className="segmented-control">
          {[
            { id: "ALL", label: "All Passes" },
            { id: "D", label: "Day Orbit" },
            { id: "N", label: "Night Orbit" }
          ].map((dn) => (
            <button
              key={dn.id}
              className={`segment-btn ${filters.daynight === dn.id ? "active" : ""}`}
              onClick={() => onFilterChange({ ...filters, daynight: dn.id })}
            >
              {dn.label}
            </button>
          ))}
        </div>
      </div>

      <div className="sidebar-divider"></div>

      {/* Live Stats Box */}
      <div className="sidebar-stats-box">
        <div className="stats-box-header">
          <span>ACTIVE MONITORING SUMMARY</span>
          {isLoading && <span className="loading-spinner-tiny"></span>}
        </div>
        <div className="stats-grid">
          <div className="stat-card">
            <span className="stat-num">{totalHotspotsCount.toLocaleString()}</span>
            <span className="stat-desc">Hotspots Visualized</span>
          </div>
          <div className="stat-card highlight-red">
            <span className="stat-num">
              {(analyticsSummary?.high_frp_count || 0).toLocaleString()}
            </span>
            <span className="stat-desc">High FRP (&gt;50MW)</span>
          </div>
        </div>
      </div>
    </aside>
  );
}
