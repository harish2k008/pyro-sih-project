import React from "react";
import { FlameIcon, CloseIcon } from "./Icons";

const CLASS_COLORS = {
  "Forest/Natural": "#dc2626",
  Agricultural: "#16a34a",
  Industrial: "#9333ea",
  Mining: "#d97706",
  Other: "#0284c7"
};

export default function HotspotModal({ hotspot, onClose }) {
  if (!hotspot) return null;

  const predClass = hotspot.predicted_class || "Other";
  const classColor = CLASS_COLORS[predClass] || "#0284c7";
  const frp = hotspot.frp || 0.0;
  const brightness = hotspot.brightness || 300.0;
  const riskLevel = hotspot.risk_level || "LOW";

  const getRiskBadgeClass = (lvl) => {
    switch (lvl) {
      case "CRITICAL": return "risk-badge critical";
      case "HIGH": return "risk-badge high";
      case "MEDIUM": return "risk-badge medium";
      default: return "risk-badge low";
    }
  };

  const probEntries = hotspot.class_probabilities
    ? Object.entries(hotspot.class_probabilities).sort((a, b) => b[1] - a[1])
    : [];

  return (
    <div className="hotspot-drawer-overlay" onClick={onClose}>
      <div className="hotspot-drawer" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div className="header-title-box">
            <div className="drawer-icon-box">
              <FlameIcon size={18} color="#ea580c" />
            </div>
            <div>
              <h2 className="drawer-title">OBSERVATION #{hotspot.id}</h2>
              <span className="drawer-subtitle">
                {hotspot.satellite || "VIIRS"} · {hotspot.instrument || "VIIRS"} · {hotspot.source || "NASA FIRMS"}
              </span>
            </div>
          </div>
          <button className="btn-close" onClick={onClose} title="Close drawer">
            <CloseIcon size={18} color="#64748b" />
          </button>
        </div>

        <div className="drawer-content">
          {/* Classification Banner */}
          <div className="classification-card" style={{ borderLeftColor: classColor }}>
            <div className="class-main">
              <span className="class-label">ML CLASSIFICATION</span>
              <span className="class-name" style={{ color: classColor }}>
                {predClass}
              </span>
            </div>
            <div className="class-conf">
              <span className="conf-label">Confidence</span>
              <span className="conf-value">
                {((hotspot.prediction_confidence || 0.85) * 100).toFixed(1)}%
              </span>
            </div>
          </div>

          {/* Key Metrics Grid */}
          <div className="metrics-grid">
            <div className="metric-box">
              <span className="metric-title">FIRE RADIATIVE POWER</span>
              <span className="metric-val text-red">{frp.toFixed(1)} <small>MW</small></span>
              <div className="meter-bar">
                <div
                  className="meter-fill bg-red"
                  style={{ width: `${Math.min(100, (frp / 60) * 100)}%` }}
                ></div>
              </div>
            </div>

            <div className="metric-box">
              <span className="metric-title">BRIGHTNESS TEMP</span>
              <span className="metric-val text-orange">{brightness.toFixed(1)} <small>K</small></span>
              <div className="meter-bar">
                <div
                  className="meter-fill bg-orange"
                  style={{ width: `${Math.min(100, ((brightness - 290) / 100) * 100)}%` }}
                ></div>
              </div>
            </div>

            <div className="metric-box">
              <span className="metric-title">RISK LEVEL</span>
              <span className={getRiskBadgeClass(riskLevel)}>{riskLevel}</span>
              <span className="metric-sub">Score: {(hotspot.risk_score || 0).toFixed(0)} / 100</span>
            </div>

            <div className="metric-box">
              <span className="metric-title">PERSISTENCE</span>
              <span className="metric-val text-purple">
                {((hotspot.persistence_score || 0) * 100).toFixed(0)}%
              </span>
              <span className="metric-sub">Spatial recurrence</span>
            </div>
          </div>

          {/* Probability Breakdown */}
          {probEntries.length > 0 && (
            <div className="drawer-section">
              <h4 className="section-heading">MODEL PROBABILITY DISTRIBUTION</h4>
              <div className="prob-bars">
                {probEntries.map(([clsName, prob]) => (
                  <div key={clsName} className="prob-row">
                    <div className="prob-info">
                      <span>{clsName}</span>
                      <span>{(prob * 100).toFixed(1)}%</span>
                    </div>
                    <div className="prob-track">
                      <div
                        className="prob-fill"
                        style={{
                          width: `${prob * 100}%`,
                          backgroundColor: CLASS_COLORS[clsName] || "#64748b"
                        }}
                      ></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Geographic Context */}
          <div className="drawer-section">
            <h4 className="section-heading">GEOGRAPHIC CONTEXT</h4>
            <div className="context-table">
              <div className="context-row">
                <span className="context-key">Country:</span>
                <span className="context-val">
                  {hotspot.country || "Unknown"} ({hotspot.country_code || "N/A"})
                </span>
              </div>
              <div className="context-row">
                <span className="context-key">Continent / Region:</span>
                <span className="context-val">
                  {hotspot.continent || "Unknown"} · {hotspot.region || "N/A"}
                </span>
              </div>
              <div className="context-row">
                <span className="context-key">Coordinates:</span>
                <span className="context-val mono">
                  {hotspot.latitude.toFixed(5)}°, {hotspot.longitude.toFixed(5)}°
                </span>
              </div>
              <div className="context-row">
                <span className="context-key">Land Cover:</span>
                <span className="context-val">
                  {hotspot.land_cover || "Open Terrain"} (Code: {hotspot.land_cover_code || 40})
                </span>
              </div>
            </div>
          </div>

          {/* Satellite Telemetry */}
          <div className="drawer-section">
            <h4 className="section-heading">SATELLITE TELEMETRY</h4>
            <div className="context-table">
              <div className="context-row">
                <span className="context-key">Acquisition Date:</span>
                <span className="context-val mono">{hotspot.acq_date}</span>
              </div>
              <div className="context-row">
                <span className="context-key">Acquisition Time:</span>
                <span className="context-val mono">{hotspot.acq_time} UTC</span>
              </div>
              <div className="context-row">
                <span className="context-key">Orbit Pass:</span>
                <span className="context-val">
                  {hotspot.daynight === "D" ? "Day Orbit" : "Night Orbit"}
                </span>
              </div>
              <div className="context-row">
                <span className="context-key">Pixel Resolution:</span>
                <span className="context-val">
                  {hotspot.scan || 0.375} km × {hotspot.track || 0.375} km
                </span>
              </div>
              <div className="context-row">
                <span className="context-key">Data Source:</span>
                <span className="context-val">
                  {hotspot.source || "NASA FIRMS VIIRS"}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
