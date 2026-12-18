"""Settings for the trip checklist: list generation, geocoding and GPS verification."""

from env._base import BaseEnv


class Env(BaseEnv):
    # How many items one generation produces.
    trips_list_size: int = 15

    # How far from an item's coordinates a GPS position may be and still verify the visit.
    trips_verify_radius_m: float = 150.0

    # OpenStreetMap Nominatim base URL; override for a self-hosted instance.
    trips_geocoding_base_url: str = "https://nominatim.openstreetmap.org"

    # The model that generates the item lists.
    trips_model: str = "mistral-small-latest"


env = Env()
