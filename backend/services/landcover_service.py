from typing import Dict, Any, Tuple

# ESA WorldCover 10m Classification Legend
ESA_WORLDCOVER_CLASSES: Dict[int, str] = {
    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare / sparse vegetation",
    70: "Snow and ice",
    80: "Permanent water bodies",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss and lichen"
}

class LandCoverService:
    @staticmethod
    def get_class_name(code: int) -> str:
        return ESA_WORLDCOVER_CLASSES.get(int(code), "Other/Unknown")

    @staticmethod
    def infer_context(land_cover_code: int, osm_industrial: int = 0, osm_mining: int = 0) -> str:
        if osm_mining:
            return "Mining / Quarrying Area"
        if osm_industrial:
            return "Industrial / Manufacturing Zone"
        return ESA_WORLDCOVER_CLASSES.get(int(land_cover_code), "Open Terrain")

landcover_service = LandCoverService()
