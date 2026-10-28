const API_BASE = "http://127.0.0.1:8000/api";

function buildQueryParams(filters = {}) {
  const params = new URLSearchParams();
  if (filters.continent && filters.continent !== "Global") {
    params.append("continent", filters.continent);
  }
  if (filters.country_code && filters.country_code !== "ALL") {
    params.append("country_code", filters.country_code);
  }
  if (filters.classification && filters.classification.length > 0) {
    params.append("classification", filters.classification.join(","));
  }
  if (filters.min_frp !== undefined && filters.min_frp > 0) {
    params.append("min_frp", filters.min_frp);
  }
  if (filters.max_frp !== undefined && filters.max_frp > 0) {
    params.append("max_frp", filters.max_frp);
  }
  if (filters.date_filter && filters.date_filter !== "all") {
    params.append("date_filter", filters.date_filter);
  }
  if (filters.daynight && filters.daynight !== "ALL") {
    params.append("daynight", filters.daynight);
  }
  return params;
}

export async function fetchSystemStatus() {
  const res = await fetch(`${API_BASE}/system/status`);
  if (!res.ok) throw new Error(`Status HTTP ${res.status}`);
  return res.json();
}

export async function triggerRefresh() {
  const res = await fetch(`${API_BASE}/system/refresh`, { method: "POST" });
  if (!res.ok) throw new Error(`Refresh HTTP ${res.status}`);
  return res.json();
}

export async function fetchGeoHierarchy() {
  const res = await fetch(`${API_BASE}/geo/hierarchy`);
  if (!res.ok) throw new Error(`Geo hierarchy HTTP ${res.status}`);
  return res.json();
}

export async function fetchCountryBounds(countryCode) {
  const res = await fetch(`${API_BASE}/geo/countries/${encodeURIComponent(countryCode)}/bounds`);
  if (!res.ok) throw new Error(`Country bounds HTTP ${res.status}`);
  return res.json();
}

export async function fetchHotspotsGeoJSON(filters = {}) {
  const params = buildQueryParams(filters);
  const limit = filters.limit || 5000;
  params.append("limit", limit);

  const res = await fetch(`${API_BASE}/hotspots/geojson?${params.toString()}`);
  if (!res.ok) throw new Error(`Hotspots GeoJSON HTTP ${res.status}`);
  return res.json();
}

export async function fetchHotspotsList(filters = {}, page = 1, limit = 50) {
  const params = buildQueryParams(filters);
  params.append("page", page);
  params.append("limit", limit);

  const res = await fetch(`${API_BASE}/hotspots?${params.toString()}`);
  if (!res.ok) throw new Error(`Hotspots list HTTP ${res.status}`);
  return res.json();
}

export async function fetchHotspotDetail(id) {
  const res = await fetch(`${API_BASE}/hotspots/${id}`);
  if (!res.ok) throw new Error(`Hotspot detail HTTP ${res.status}`);
  return res.json();
}

export async function fetchAnalyticsSummary(filters = {}) {
  const params = buildQueryParams(filters);

  const res = await fetch(`${API_BASE}/analytics/summary?${params.toString()}`);
  if (!res.ok) throw new Error(`Analytics HTTP ${res.status}`);
  return res.json();
}

export async function fetchAnalyticsTimeline(filters = {}) {
  const params = buildQueryParams(filters);

  const res = await fetch(`${API_BASE}/analytics/timeline?${params.toString()}`);
  if (!res.ok) throw new Error(`Timeline HTTP ${res.status}`);
  return res.json();
}
