import React from "react";
import { AlertIcon } from "./Icons";

export default function FreshnessBanner({ systemStatus }) {
  if (!systemStatus) return null;

  const status = systemStatus.status || "live";
  const latestObs = systemStatus.latest_satellite_observation;
  const lastFetch = systemStatus.last_successful_fetch;
  const ageSeconds = systemStatus.data_age_seconds || 0;

  const formatTimestamp = (isoStr) => {
    if (!isoStr) return "Awaiting data...";
    try {
      const d = new Date(isoStr);
      return d.toISOString().replace("T", " ").substring(0, 16) + " UTC";
    } catch {
      return isoStr;
    }
  };

  const formatAge = (seconds) => {
    if (seconds < 60) return `${seconds} seconds`;
    const mins = Math.floor(seconds / 60);
    if (mins < 60) return `${mins} minutes`;
    const hrs = Math.floor(mins / 60);
    const remMins = mins % 60;
    if (hrs < 24) return `${hrs}h ${remMins}m`;
    const days = Math.floor(hrs / 24);
    return `${days}d ${hrs % 24}h`;
  };

  return (
    <div className={`freshness-banner ${status}`}>
      <div className="banner-content">
        <div className="banner-left">
          {status === "live" && (
            <span className="banner-indicator live">
              <span className="dot"></span>
              <strong>LIVE MONITORING</strong> — Genuine NASA FIRMS Satellite Thermal Observations
            </span>
          )}
          {status === "delayed" && (
            <span className="banner-indicator delayed">
              <span className="dot"></span>
              <strong>DATA DELAYED</strong> — Showing latest available verified satellite observations (orbit pass delay)
            </span>
          )}
          {status === "unavailable" && (
            <span className="banner-indicator unavailable">
              <AlertIcon size={14} color="#dc2626" />
              <strong>NASA DATA TEMPORARILY UNAVAILABLE</strong> — Displaying cached satellite telemetry
            </span>
          )}
        </div>

        <div className="banner-meta">
          <div className="meta-item">
            <span className="meta-label">Latest Satellite Observation:</span>
            <span className="meta-val">{formatTimestamp(latestObs)}</span>
          </div>
          <div className="meta-divider">/</div>
          <div className="meta-item">
            <span className="meta-label">Last System Sync:</span>
            <span className="meta-val">{formatTimestamp(lastFetch)}</span>
          </div>
          <div className="meta-divider">/</div>
          <div className="meta-item">
            <span className="meta-label">Age:</span>
            <span className="meta-val highlight">{formatAge(ageSeconds)} old</span>
          </div>
        </div>
      </div>
    </div>
  );
}
