import React from "react";
import { ChartIcon, CloseIcon } from "./Icons";

const CLASS_COLORS = {
  "Forest/Natural": "#dc2626",
  Agricultural: "#16a34a",
  Industrial: "#9333ea",
  Mining: "#d97706",
  Other: "#0284c7"
};

export default function AnalyticsPanel({ analytics, onClose }) {
  if (!analytics) return null;

  return (
    <div className="analytics-modal-overlay" onClick={onClose}>
      <div className="analytics-modal" onClick={(e) => e.stopPropagation()}>
        <div className="analytics-header">
          <div className="analytics-title-group">
            <div className="analytics-icon-box">
              <ChartIcon size={20} color="#2563eb" />
            </div>
            <div>
              <h2 className="analytics-title">GLOBAL THERMAL INTELLIGENCE REPORT</h2>
              <span className="analytics-subtitle">
                Multi-satellite aggregation and spatial anomaly analytics
              </span>
            </div>
          </div>
          <button className="btn-close" onClick={onClose}>
            <CloseIcon size={18} color="#64748b" />
          </button>
        </div>

        <div className="analytics-body">
          {/* Key Metric Highlights */}
          <div className="analytics-kpi-grid">
            <div className="kpi-card">
              <span className="kpi-label">TOTAL THERMAL ANOMALIES</span>
              <span className="kpi-val">{analytics.total_hotspots?.toLocaleString() || 0}</span>
              <span className="kpi-sub">Active observations</span>
            </div>

            <div className="kpi-card red-glow">
              <span className="kpi-label">HIGH INTENSITY (&gt; 50 MW)</span>
              <span className="kpi-val text-red">{analytics.high_frp_count?.toLocaleString() || 0}</span>
              <span className="kpi-sub">Severe wildfire / flare events</span>
            </div>

            <div className="kpi-card">
              <span className="kpi-label">AVERAGE FIRE RADIATIVE POWER</span>
              <span className="kpi-val text-orange">{(analytics.avg_frp || 0).toFixed(1)} <small>MW</small></span>
              <span className="kpi-sub">Peak: {(analytics.max_frp || 0).toFixed(1)} MW</span>
            </div>

            <div className="kpi-card">
              <span className="kpi-label">PERSISTENT THERMAL SITES</span>
              <span className="kpi-val text-purple">{analytics.persistent_count?.toLocaleString() || 0}</span>
              <span className="kpi-sub">Recurring thermal sources</span>
            </div>
          </div>

          <div className="analytics-sections-grid">
            {/* Classification Breakdown */}
            <div className="analytics-section-card">
              <h3 className="card-heading">CLASSIFICATION DISTRIBUTION</h3>
              <div className="distribution-list">
                {(analytics.classification_breakdown || []).map((c) => {
                  const color = CLASS_COLORS[c.category] || "#64748b";
                  return (
                    <div key={c.category} className="dist-item">
                      <div className="dist-header">
                        <span className="dist-name">
                          <span className="dot" style={{ backgroundColor: color }}></span>
                          {c.category}
                        </span>
                        <span className="dist-stats">
                          <strong>{c.count.toLocaleString()}</strong> ({c.percentage}%)
                        </span>
                      </div>
                      <div className="dist-track">
                        <div
                          className="dist-fill"
                          style={{ width: `${c.percentage}%`, backgroundColor: color }}
                        ></div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Continental Breakdown */}
            <div className="analytics-section-card">
              <h3 className="card-heading">CONTINENTAL DISTRIBUTION</h3>
              <div className="distribution-list">
                {(analytics.continental_breakdown || []).map((cont) => {
                  const pct = analytics.total_hotspots
                    ? ((cont.count / analytics.total_hotspots) * 100).toFixed(1)
                    : 0;
                  return (
                    <div key={cont.continent} className="dist-item">
                      <div className="dist-header">
                        <span className="dist-name">{cont.continent}</span>
                        <span className="dist-stats">
                          <strong>{cont.count.toLocaleString()}</strong> ({pct}%)
                        </span>
                      </div>
                      <div className="dist-track">
                        <div
                          className="dist-fill bg-blue"
                          style={{ width: `${pct}%` }}
                        ></div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Top 10 Affected Countries */}
          <div className="analytics-section-card full-width">
            <h3 className="card-heading">TOP AFFECTED COUNTRIES & TERRITORIES</h3>
            <div className="table-responsive">
              <table className="pyro-table">
                <thead>
                  <tr>
                    <th>Rank</th>
                    <th>Country / Territory</th>
                    <th>Code</th>
                    <th>Continent</th>
                    <th>Total Observations</th>
                    <th>Avg FRP</th>
                    <th>Peak FRP</th>
                  </tr>
                </thead>
                <tbody>
                  {(analytics.top_countries || []).map((c, i) => (
                    <tr key={c.country}>
                      <td className="rank-cell">#{i + 1}</td>
                      <td className="country-cell">
                        <strong>{c.country}</strong>
                      </td>
                      <td><span className="code-pill">{c.country_code}</span></td>
                      <td>{c.continent}</td>
                      <td><strong>{c.count.toLocaleString()}</strong></td>
                      <td>{c.avg_frp.toFixed(1)} MW</td>
                      <td className="text-red"><strong>{c.max_frp.toFixed(1)} MW</strong></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
