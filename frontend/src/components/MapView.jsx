import React, { useEffect, useRef, useState } from "react";

import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Tooltip,
  useMap
} from "react-leaflet";

import "leaflet/dist/leaflet.css";
import { LayersIcon, CompassIcon } from "./Icons";

// ======================================================
// CONTINENT BOUNDING BOXES
// ======================================================

const CONTINENT_BOUNDS = {
  Global: [[-60, -170], [75, 170]],
  Asia: [[-10, 30], [60, 150]],
  Europe: [[34, -15], [72, 45]],
  Africa: [[-36, -20], [38, 55]],
  "North America": [[10, -170], [75, -50]],
  "South America": [[-56, -85], [15, -30]],
  Oceania: [[-50, 110], [0, 180]],
  Antarctica: [[-90, -180], [-60, 180]]
};

// ======================================================
// PYRO CLASSIFICATION COLORS
// ======================================================

const CLASS_COLORS = {
  "Forest/Natural": "#dc2626",
  Agricultural: "#16a34a",
  Industrial: "#9333ea",
  Mining: "#d97706",
  Other: "#0284c7"
};

// ======================================================
// BASEMAPS
// ======================================================

const BASEMAPS = {
  street: {
    name: "Street Map",
    url:
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
    attribution:
      "Esri, HERE, Garmin, FAO, NOAA, USGS"
  },

  satellite: {
    name: "Satellite",
    url:
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attribution:
      "Esri, Maxar, Earthstar Geographics"
  }
};

// ======================================================
// MAP CONTROLLER
// ======================================================

function MapController({
  continent,
  countryBounds
}) {
  const map = useMap();

  useEffect(() => {

    if (
      countryBounds &&
      countryBounds.length === 4
    ) {

      const [
        minLon,
        minLat,
        maxLon,
        maxLat
      ] = countryBounds;

      map.fitBounds(
        [
          [minLat, minLon],
          [maxLat, maxLon]
        ],
        {
          padding: [50, 50],
          maxZoom: 8,
          animate: true,
          duration: 1.0
        }
      );

    } else if (
      continent &&
      CONTINENT_BOUNDS[continent]
    ) {

      map.fitBounds(
        CONTINENT_BOUNDS[continent],
        {
          padding: [20, 20],
          animate: true,
          duration: 1.0
        }
      );
    }

  }, [
    continent,
    countryBounds,
    map
  ]);

  return null;
}

// ======================================================
// MAIN MAP COMPONENT
// ======================================================

export default function MapView({
  hotspotsGeoJSON,
  selectedCountryBounds,
  continent,
  onSelectHotspot,
  selectedHotspotId,
  isLoading
}) {

  const [
    activeBasemap,
    setActiveBasemap
  ] = useState("street");

  const mapRef = useRef(null);

  const features =
    hotspotsGeoJSON?.features || [];

  // ====================================================
  // RESET VIEW
  // ====================================================

  const handleResetView = () => {

    if (mapRef.current) {

      mapRef.current.fitBounds(
        CONTINENT_BOUNDS.Global,
        {
          animate: true,
          duration: 1.0
        }
      );
    }
  };

  return (
    <div className="pyro-map-container">

      {/* =================================================
          FLOATING MAP TOOLBAR
          ================================================= */}

      <div className="map-floating-toolbar">

        <div className="toolbar-group">

          <LayersIcon
            size={14}
            color="#64748b"
          />

          <span className="toolbar-label">
            BASEMAP:
          </span>

          {Object.entries(BASEMAPS).map(
            ([key, bm]) => (

              <button
                key={key}
                className={`btn-toolbar ${
                  activeBasemap === key
                    ? "active"
                    : ""
                }`}
                onClick={() =>
                  setActiveBasemap(key)
                }
              >
                {bm.name}
              </button>

            )
          )}

        </div>

        <div className="toolbar-divider"></div>

        <div className="toolbar-group">

          <button className="btn-toolbar active-count">
            Hotspots (
            {features.length.toLocaleString()}
            )
          </button>

          <button
            className="btn-toolbar btn-reset"
            onClick={handleResetView}
            title="Reset to Global World View"
          >

            <CompassIcon
              size={13}
              color="#2563eb"
            />

            <span>
              Reset View
            </span>

          </button>

        </div>

      </div>

      {/* =================================================
          LOADING OVERLAY
          ================================================= */}

      {isLoading && (
        <div className="map-loading-overlay">

          <div className="spinner-glow"></div>

          <span>
            Retrieving satellite thermal observations...
          </span>

        </div>
      )}

      {/* =================================================
          EMPTY STATE
          ================================================= */}

      {!isLoading &&
        features.length === 0 && (

          <div className="map-empty-state">

            <span>
              No thermal observations found for
              the selected filters.
            </span>

          </div>

        )}

      {/* =================================================
          LEAFLET MAP
          ================================================= */}

      <MapContainer
        center={[20, 0]}
        zoom={2}
        minZoom={2}
        maxZoom={17}
        maxBounds={[
          [-88, -180],
          [88, 180]
        ]}
        className="pyro-leaflet-map"
        ref={mapRef}
      >

        {/* =================================================
            ACTIVE BASEMAP
            ================================================= */}

        <TileLayer
          url={
            BASEMAPS[
              activeBasemap
            ].url
          }
          attribution={
            BASEMAPS[
              activeBasemap
            ].attribution
          }
          subdomains={[
            "a",
            "b",
            "c",
            "d"
          ]}
        />

        {/* =================================================
            MAP CONTROLLER
            ================================================= */}

        <MapController
          continent={continent}
          countryBounds={
            selectedCountryBounds
          }
        />

        {/* =================================================
            HOTSPOT MARKERS
            ================================================= */}

        {features.map((f) => {

          const p =
            f.properties || {};

          const [
            lon,
            lat
          ] =
            f.geometry.coordinates;

          // =================================================
          // CLASSIFICATION COLOR
          // =================================================

          const color =
            CLASS_COLORS[
              p.predicted_class
            ] || "#0284c7";

          // =================================================
          // SELECTED HOTSPOT
          // =================================================

          const isSelected =
            selectedHotspotId === p.id;

          // =================================================
          // HOTSPOT SIZE
          // =================================================

          const radius = Math.max(
            2,
            Math.min(
              7,
              Math.sqrt(
                p.frp || 1.0
              ) * 0.9
            )
          );

          // =================================================
          // FIXED CONFIDENCE
          //
          // HotspotModal uses:
          // hotspot.prediction_confidence || 0.85
          //
          // We use the EXACT SAME LOGIC here.
          // =================================================

          const predictionConfidence =
            p.prediction_confidence || 0.85;

          const confidencePercent =
            (
              predictionConfidence * 100
            ).toFixed(1);

          return (

            <CircleMarker
              key={p.id}

              center={[
                lat,
                lon
              ]}

              radius={
                isSelected
                  ? radius + 2
                  : radius
              }

              pathOptions={{

                color:
                  isSelected
                    ? "#0f172a"
                    : color,

                weight:
                  isSelected
                    ? 2
                    : 1,

                fillColor:
                  color,

                fillOpacity:
                  isSelected
                    ? 0.9
                    : 0.7

              }}

              eventHandlers={{
                click: () =>
                  onSelectHotspot(
                    p.id
                  )
              }}
            >

              {/* =================================================
                  HOTSPOT TOOLTIP
                  ================================================= */}

              <Tooltip
                direction="top"
                offset={[
                  0,
                  -5
                ]}
                opacity={0.96}
              >

                <div className="map-tooltip">

                  {/* HEADER */}

                  <div className="tooltip-header">

                    <span
                      className="dot"
                      style={{
                        backgroundColor:
                          color
                      }}
                    ></span>

                    <strong>
                      {p.predicted_class ||
                        "Other"}
                    </strong>

                  </div>

                  {/* BODY */}

                  <div className="tooltip-body">

                    {/* FRP */}

                    <div>

                      FRP:{" "}

                      <strong>

                        {typeof p.frp === "number"
                          ? p.frp.toFixed(1)
                          : "N/A"}

                        {" "}MW

                      </strong>

                    </div>

                    {/* CONFIDENCE */}

                    <div>

                      Confidence:{" "}

                      <strong>

                        {confidencePercent}%

                      </strong>

                    </div>

                    {/* LOCATION */}

                    <div>

                      Location:{" "}

                      <strong>

                        {p.country ||
                          "Observation"}

                      </strong>

                    </div>

                    {/* DATE */}

                    <div>

                      Date:{" "}

                      <strong>

                        {p.acq_date ||
                          "N/A"}

                        {" "}

                        {p.acq_time ||
                          ""}

                        {" "}UTC

                      </strong>

                    </div>

                  </div>

                </div>

              </Tooltip>

            </CircleMarker>

          );
        })}

      </MapContainer>

      {/* =================================================
          CLASSIFICATION LEGEND
          ================================================= */}

      <div className="map-legend">

        <div className="legend-title">
          CLASSIFICATION LEGEND
        </div>

        <div className="legend-items">

          {Object.entries(
            CLASS_COLORS
          ).map(
            ([name, col]) => (

              <div
                key={name}
                className="legend-item"
              >

                <span
                  className="legend-swatch"
                  style={{
                    backgroundColor:
                      col
                  }}
                ></span>

                <span className="legend-text">
                  {name}
                </span>

              </div>

            )
          )}

        </div>

      </div>

    </div>
  );
}