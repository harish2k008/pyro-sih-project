import os
import joblib
import logging
from typing import Dict, Any, List, Optional
import numpy as np
from backend.config import settings
from backend.services.feature_service import build_feature_dataframe

logger = logging.getLogger("pyro.ml_service")

class MLService:
    _instance: Optional["MLService"] = None

    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path or settings.MODEL_PATH
        self.bundle: Optional[Dict[str, Any]] = None
        self.model = None
        self.classes: List[str] = []
        self._load_model()

    @classmethod
    def get_instance(cls) -> "MLService":
        if cls._instance is None:
            cls._instance = MLService()
        return cls._instance

    def _load_model(self):
        if not os.path.exists(self.model_path):
            logger.warning(f"ML Model bundle not found at {self.model_path}. Fallback heuristic will be used.")
            return

        try:
            logger.info(f"Loading ML model from {self.model_path}...")
            self.bundle = joblib.load(self.model_path)
            self.model = self.bundle.get("model")
            self.classes = self.bundle.get("classes", ["Agricultural", "Forest/Natural", "Industrial", "Mining", "Other"])
            logger.info(f"Loaded {self.bundle.get('model_name', 'Random Forest')} with {len(self.classes)} classes. Accuracy: {self.bundle.get('accuracy')}")
        except Exception as e:
            logger.error(f"Error loading ML model bundle: {e}", exc_info=True)

    def predict_batch(self, hotspots: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Predict classes and probabilities for a batch of hotspots."""
        if not hotspots:
            return []

        if self.model is None:
            # Heuristic fallback
            return [self._heuristic_classify(h) for h in hotspots]

        try:
            X = build_feature_dataframe(hotspots)
            preds = self.model.predict(X)
            probs = self.model.predict_proba(X)

            results = []
            for i, (pred, prob_row) in enumerate(zip(preds, probs)):
                prob_dict = {cls_name: round(float(prob), 4) for cls_name, prob in zip(self.classes, prob_row)}
                conf = round(float(np.max(prob_row)), 4)
                results.append({
                    "predicted_class": str(pred),
                    "prediction_confidence": conf,
                    "class_probabilities": prob_dict
                })
            return results
        except Exception as e:
            logger.error(f"Prediction failed, falling back to heuristics: {e}")
            return [self._heuristic_classify(h) for h in hotspots]

    def predict_single(self, hotspot: Dict[str, Any]) -> Dict[str, Any]:
        res = self.predict_batch([hotspot])
        return res[0] if res else self._heuristic_classify(hotspot)

    def _heuristic_classify(self, h: Dict[str, Any]) -> Dict[str, Any]:
        lc = int(h.get("land_cover_code") or 40)
        frp = float(h.get("frp") or 0.0)
        persistent = int(h.get("persistent_flag") or 0)

        if persistent and frp > 30:
            pred = "Industrial"
            conf = 0.85
        elif lc == 10:
            pred = "Forest/Natural"
            conf = 0.88
        elif lc == 40:
            pred = "Agricultural"
            conf = 0.82
        elif lc == 50:
            pred = "Industrial"
            conf = 0.75
        else:
            pred = "Other"
            conf = 0.65

        prob_dict = {
            "Agricultural": 0.1,
            "Forest/Natural": 0.1,
            "Industrial": 0.1,
            "Mining": 0.05,
            "Other": 0.05
        }
        prob_dict[pred] = conf
        return {
            "predicted_class": pred,
            "prediction_confidence": conf,
            "class_probabilities": prob_dict
        }

ml_service = MLService.get_instance()
