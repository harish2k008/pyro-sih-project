from typing import Dict, Any

class PersistenceService:
    @staticmethod
    def calculate_persistence_score(nearby_count: int, is_industrial: bool = False) -> float:
        """
        Computes persistence score from 0.0 to 1.0.
        Higher scores indicate stationary, recurring thermal anomalies (e.g., flare stacks, steel plants).
        """
        if nearby_count <= 1:
            return 0.0
        score = min(1.0, 0.2 + (nearby_count - 1) * 0.15)
        if is_industrial:
            score = min(1.0, score + 0.2)
        return round(score, 2)

    @staticmethod
    def calculate_risk_score(hotspot: Dict[str, Any]) -> Dict[str, Any]:
        """
        Computes composite wildfire / thermal risk score (0 - 100) and risk level.
        Factors:
        - FRP (Fire Radiative Power): 0 - 50+ MW
        - Brightness Temperature: > 350K
        - Land Cover (Forest/Cropland vs barren)
        - Confidence numeric (0 - 100)
        """
        frp = float(hotspot.get("frp") or 0.0)
        brightness = float(hotspot.get("brightness") or 310.0)
        conf = float(hotspot.get("confidence_numeric") or 80.0)
        land_cover_code = int(hotspot.get("land_cover_code") or 40)
        pred_class = str(hotspot.get("predicted_class") or "")

        # Base FRP score (up to 40 pts)
        frp_score = min(40.0, (frp / 100.0) * 40.0)

        # Brightness score (up to 25 pts)
        # Normal ambient is ~300K, intense fire is >360K
        b_score = min(25.0, max(0.0, (brightness - 305.0) / 60.0 * 25.0))

        # Confidence score (up to 15 pts)
        c_score = (conf / 100.0) * 15.0

        # Vulnerability / Land Cover score (up to 20 pts)
        v_score = 10.0
        if land_cover_code == 10 or pred_class == "Forest/Natural":  # Forest
            v_score = 20.0
        elif land_cover_code == 40 or pred_class == "Agricultural": # Cropland
            v_score = 12.0
        elif land_cover_code == 50 or pred_class == "Industrial":   # Urban/Industrial
            v_score = 8.0

        total_risk = min(100.0, round(frp_score + b_score + c_score + v_score, 1))

        if total_risk >= 75.0:
            level = "CRITICAL"
        elif total_risk >= 50.0:
            level = "HIGH"
        elif total_risk >= 25.0:
            level = "MEDIUM"
        else:
            level = "LOW"

        return {
            "risk_score": total_risk,
            "risk_level": level
        }

persistence_service = PersistenceService()
