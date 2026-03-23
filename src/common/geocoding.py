"""Geocoding utility — resolve place names to bounding boxes."""

from __future__ import annotations

import logging

from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

from src.common.config import get_settings
from src.common.models import BoundingBox, SpatialConstraint

logger = logging.getLogger(__name__)


def geocode_region(region_name: str) -> SpatialConstraint:
    """Resolve a region name to a SpatialConstraint with bounding box.

    Uses OpenStreetMap / Nominatim.  Falls back to None bbox on failure.
    """
    settings = get_settings()
    geolocator = Nominatim(user_agent=settings.geocoding_user_agent, timeout=10)

    try:
        location = geolocator.geocode(region_name, exactly_one=True, viewbox=None)
        if location is None:
            logger.warning("Geocoding returned no results for '%s'", region_name)
            return SpatialConstraint(region_name=region_name)

        raw = location.raw
        bbox = raw.get("boundingbox")  # [south_lat, north_lat, west_lon, east_lon]

        if bbox and len(bbox) == 4:
            south, north, west, east = (float(v) for v in bbox)
            bounding_box = BoundingBox(
                min_lat=south, max_lat=north, min_lon=west, max_lon=east
            )
        else:
            logger.warning(
                "Geocoding returned no bounding box for '%s'", region_name
            )
            bounding_box = None

        return SpatialConstraint(region_name=region_name, bounding_box=bounding_box)

    except (GeocoderTimedOut, GeocoderServiceError) as exc:
        logger.error("Geocoding failed for '%s': %s", region_name, exc)
        return SpatialConstraint(region_name=region_name)
