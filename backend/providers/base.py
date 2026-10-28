from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class SatelliteDataProvider(ABC):
    @abstractmethod
    def get_provider_name(self) -> str:
        """Returns the human-readable identifier of the provider."""
        pass

    @abstractmethod
    def fetch_latest_observations(self, source_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Retrieves real thermal hotspot observations from the satellite source.
        Returns list of standardized observation dicts.
        """
        pass
