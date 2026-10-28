import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
from backend.config import settings

logger = logging.getLogger("pyro.geo_enrichment")

# Common country aliases and variants for robust global matching
COMMON_ALIASES = {
    "USA": "US",
    "UNITED STATES": "US",
    "UNITED STATES OF AMERICA": "US",
    "UK": "GB",
    "UNITED KINGDOM": "GB",
    "GREAT BRITAIN": "GB",
    "RUSSIA": "RU",
    "RUSSIAN FEDERATION": "RU",
    "SOUTH KOREA": "KR",
    "KOREA, REPUBLIC OF": "KR",
    "NORTH KOREA": "KP",
    "IRAN": "IR",
    "VIETNAM": "VN",
    "VIET NAM": "VN",
    "DRC": "CD",
    "DEMOCRATIC REPUBLIC OF THE CONGO": "CD",
    "DEM. REP. CONGO": "CD",
    "CONGO": "CG",
    "REPUBLIC OF THE CONGO": "CG",
    "TANZANIA": "TZ",
    "UNITED REPUBLIC OF TANZANIA": "TZ",
    "UAE": "AE",
    "UNITED ARAB EMIRATES": "AE",
    "SYRIA": "SY",
    "SYRIAN ARAB REPUBLIC": "SY",
    "VENEZUELA": "VE",
    "BOLIVIA": "BO",
    "LAOS": "LA",
    "MOLDOVA": "MD",
    "MACEDONIA": "MK",
    "NORTH MACEDONIA": "MK",
    "CZECH REPUBLIC": "CZ",
    "CZECHIA": "CZ",
    "BURMA": "MM",
    "MYANMAR": "MM",
    "IVORY COAST": "CI",
    "COTE D'IVOIRE": "CI",
    "CÔTE D'IVOIRE": "CI",
    "INDIA": "IN",
    "IND": "IN",
    "INDONESIA": "ID",
    "IDN": "ID",
    "BRAZIL": "BR",
    "BRA": "BR",
    "AUSTRALIA": "AU",
    "AUS": "AU",
    "CANADA": "CA",
    "CAN": "CA",
    "CHINA": "CN",
    "CHN": "CN",
    "GERMANY": "DE",
    "DEU": "DE",
    "FRANCE": "FR",
    "FRA": "FR",
    "JAPAN": "JP",
    "JPN": "JP",
    "SOUTH AFRICA": "ZA",
    "ZAF": "ZA",
    "MEXICO": "MX",
    "MEX": "MX",
    "SPAIN": "ES",
    "ESP": "ES",
    "ITALY": "IT",
    "ITA": "IT",
    "ARGENTINA": "AR",
    "ARG": "AR"
}

class GeoEnrichmentService:
    _instance: Optional["GeoEnrichmentService"] = None

    def __init__(self, geojson_path: Optional[str] = None):
        self.geojson_path = geojson_path or settings.GLOBAL_BOUNDARIES_PATH
        self.geometries: List[Any] = []
        self.properties: List[Dict[str, Any]] = []
        self.tree: Optional[STRtree] = None
        self.country_lookup: Dict[str, Dict[str, Any]] = {}
        self.unique_countries: List[Dict[str, Any]] = []
        self.continents_set: set = set()
        self._load_dataset()

    @classmethod
    def get_instance(cls) -> "GeoEnrichmentService":
        if cls._instance is None:
            cls._instance = GeoEnrichmentService()
        return cls._instance

    def _load_dataset(self):
        p = Path(self.geojson_path)
        if not p.exists():
            logger.warning(f"Boundary file {self.geojson_path} not found. Geo-enrichment disabled.")
            return

        try:
            logger.info(f"Loading global boundaries from {self.geojson_path}...")
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)

            geoms = []
            props = []
            seen_codes = set()

            for f in data.get("features", []):
                geom = shape(f["geometry"])
                prop = f.get("properties", {})

                name = prop.get("NAME") or prop.get("ADMIN") or "Unknown"
                iso_a2 = prop.get("ISO_A2") or prop.get("ISO_A2_EH") or ""
                if iso_a2 == "-99" or not iso_a2 or len(iso_a2) != 2:
                    iso_a2 = prop.get("POSTAL") or prop.get("ADM0_A3", "")[:2]

                iso_a2 = iso_a2.upper()

                iso_a3 = prop.get("ISO_A3") or prop.get("ISO_A3_EH") or prop.get("ADM0_A3") or ""
                iso_a3 = iso_a3.upper()

                continent = prop.get("CONTINENT") or "Unknown"
                if continent == "Seven seas (open ocean)":
                    continent = "Oceania"

                region = prop.get("SUBREGION") or prop.get("REGION_WB") or continent

                minx, miny, maxx, maxy = geom.bounds

                aliases = set()
                if iso_a2:
                    aliases.add(iso_a2)
                if iso_a3:
                    aliases.add(iso_a3)
                aliases.add(name)
                aliases.add(name.upper())
                aliases.add(name.lower())
                admin_name = prop.get("ADMIN")
                if admin_name:
                    aliases.add(admin_name)
                    aliases.add(admin_name.upper())

                country_info = {
                    "country": name,
                    "country_code": iso_a2,
                    "iso_a3": iso_a3,
                    "continent": continent,
                    "region": region,
                    "bounds": [float(minx), float(miny), float(maxx), float(maxy)],
                    "aliases": list(aliases)
                }

                geoms.append(geom)
                props.append(country_info)
                self.continents_set.add(continent)

                # Index in country_lookup
                if iso_a2:
                    self.country_lookup[iso_a2] = country_info
                if iso_a3:
                    self.country_lookup[iso_a3] = country_info
                self.country_lookup[name.lower()] = country_info
                self.country_lookup[name.upper()] = country_info
                if admin_name:
                    self.country_lookup[admin_name.lower()] = country_info
                    self.country_lookup[admin_name.upper()] = country_info

                if iso_a2 and iso_a2 not in seen_codes:
                    seen_codes.add(iso_a2)
                    self.unique_countries.append(country_info)

            # Add common aliases
            for alias_key, target_code in COMMON_ALIASES.items():
                if target_code in self.country_lookup:
                    target_info = self.country_lookup[target_code]
                    self.country_lookup[alias_key.lower()] = target_info
                    self.country_lookup[alias_key.upper()] = target_info
                    if alias_key not in target_info["aliases"]:
                        target_info["aliases"].append(alias_key)

            self.geometries = geoms
            self.properties = props
            self.tree = STRtree(self.geometries)
            logger.info(f"Loaded {len(self.geometries)} country polygons and built STRtree spatial index.")

        except Exception as e:
            logger.error(f"Failed to load boundaries dataset: {e}", exc_info=True)

    def normalize_country(self, country_identifier: Optional[str]) -> Optional[Dict[str, Any]]:
        """
        Robustly normalizes any country input (ISO-2, ISO-3, English name, lowercase, etc.)
        into standard canonical country metadata with all valid SQL matching aliases.
        """
        if not country_identifier:
            return None

        clean = country_identifier.strip()
        if clean.upper() in ["ALL", "GLOBAL", ""]:
            return None

        # 1. Direct lookup by code or name
        if clean.upper() in self.country_lookup:
            return self.country_lookup[clean.upper()]
        if clean.lower() in self.country_lookup:
            return self.country_lookup[clean.lower()]

        # 2. Substring or partial match
        clean_lower = clean.lower()
        for c in self.unique_countries:
            if clean_lower == c["country"].lower() or clean_lower in c["country"].lower():
                return c

        # 3. Fallback: return structure with clean identifier
        return {
            "country": clean,
            "country_code": clean.upper(),
            "iso_a3": clean.upper(),
            "continent": "Global",
            "region": clean,
            "bounds": None,
            "aliases": [clean, clean.upper(), clean.lower()]
        }

    def resolve_location(self, latitude: float, longitude: float) -> Dict[str, str]:
        """
        Sub-millisecond reverse geocoding from (lat, lon) to Country, ISO-2 Code, Continent, and Region.
        Uses point-in-polygon spatial index with coastal snap.
        """
        default_res = {
            "country": "Unknown",
            "country_code": "UN",
            "continent": "Unknown",
            "region": "Unknown"
        }

        if self.tree is None or not self.geometries:
            return default_res

        try:
            pt = Point(longitude, latitude)

            # 1. Direct geometric intersection (on land)
            indices = self.tree.query(pt, predicate="intersects")
            if len(indices) > 0:
                idx = int(indices[0])
                info = self.properties[idx]
                return {
                    "country": info["country"],
                    "country_code": info["country_code"],
                    "continent": info["continent"],
                    "region": info["region"]
                }

            # 2. Coastal/offshore proximity snap (within ~0.75 degrees ~= 80km of shore)
            nearest_idx = self.tree.nearest(pt)
            if nearest_idx is not None:
                nearest_geom = self.geometries[nearest_idx]
                dist = nearest_geom.distance(pt)
                if dist <= 0.75:
                    info = self.properties[nearest_idx]
                    return {
                        "country": info["country"],
                        "country_code": info["country_code"],
                        "continent": info["continent"],
                        "region": info["region"]
                    }

            # 3. High seas / International waters
            return {
                "country": "International Waters",
                "country_code": "IW",
                "continent": "Ocean",
                "region": "High Seas"
            }

        except Exception as e:
            logger.debug(f"Error resolving ({latitude}, {longitude}): {e}")
            return default_res

    def get_country_bounds(self, country_identifier: str) -> Optional[List[float]]:
        info = self.normalize_country(country_identifier)
        if info:
            return info.get("bounds")
        return None

    def get_all_continents(self) -> List[str]:
        return [
            "Global",
            "Asia",
            "Europe",
            "Africa",
            "North America",
            "South America",
            "Oceania",
            "Antarctica"
        ]

geo_enrichment = GeoEnrichmentService.get_instance()
