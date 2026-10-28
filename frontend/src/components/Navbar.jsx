import React, { useEffect, useState } from "react";
import {
  FlameIcon,
  RefreshIcon,
  ChartIcon
} from "./Icons";

export default function Navbar({
  systemStatus,
  onRefresh,
  isRefreshing,
  onToggleAnalytics,
  showAnalytics
}) {
  const [utcTime, setUtcTime] = useState("");

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();

      setUtcTime(
        now.toLocaleTimeString("en-IN", {
          hour: "2-digit",
          minute: "2-digit",
          hour12: true
        })
      );
    };

    updateTime();

    const timer = setInterval(updateTime, 1000);

    return () => clearInterval(timer);
  }, []);

  const formatAge = (seconds) => {
    if (seconds === undefined || seconds === null) {
      return "N/A";
    }

    if (seconds < 60) {
      return `${seconds}s`;
    }

    const mins = Math.floor(seconds / 60);

    if (mins < 60) {
      return `${mins}m`;
    }

    const hrs = Math.floor(mins / 60);

    if (hrs < 24) {
      return `${hrs}h`;
    }

    const days = Math.floor(hrs / 24);
    const remainingHours = hrs % 24;

    if (remainingHours === 0) {
      return `${days}d`;
    }

    return `${days}d ${remainingHours}h`;
  };

  return (
    <header className="pyro-header">

      {/* =================================================
          LEFT SECTION
          ================================================= */}

      <div className="header-left">

        {/* PYRO BRAND */}
        <div className="brand-logo">

          <div className="flame-icon-box">
            <FlameIcon
              size={20}
              color="#ea580c"
            />
          </div>

          <div className="brand-text">

            <span className="brand-title">
              PYRO
            </span>

            <span className="brand-subtitle">
              THERMAL INTELLIGENCE
            </span>

          </div>

        </div>


        {/* DIVIDER */}
        <div className="header-divider"></div>


        {/* LATEST OBSERVATION */}
        <div className="freshness-stat">

          <span className="stat-label">
            LATEST:
          </span>

          <span className="stat-value">
            {formatAge(
              systemStatus?.data_age_seconds
            )}
          </span>

        </div>

      </div>


      {/* =================================================
          CENTER
          ================================================= */}

      <div className="header-center"></div>


      {/* =================================================
          RIGHT SECTION
          ================================================= */}

      <div className="header-right">

        {/* CURRENT TIME */}
        <div className="utc-clock">
          {utcTime}
        </div>


        {/* SYNC NASA */}
        <button
          className={`btn-sync ${
            isRefreshing ? "spinning" : ""
          }`}
          onClick={onRefresh}
          disabled={isRefreshing}
          title="Refresh satellite data"
        >

          <RefreshIcon
            size={14}
            color="#2563eb"
            className="refresh-svg"
          />

          <span>
            {isRefreshing
              ? "Syncing..."
              : "Sync NASA"}
          </span>

        </button>


        {/* ANALYTICS */}
        <button
          className={`btn-analytics ${
            showAnalytics ? "active" : ""
          }`}
          onClick={onToggleAnalytics}
          title="Open analytics"
        >

          <ChartIcon
            size={14}
            color={
              showAnalytics
                ? "#2563eb"
                : "#475569"
            }
          />

          <span>
            Analytics
          </span>

        </button>

      </div>

    </header>
  );
}