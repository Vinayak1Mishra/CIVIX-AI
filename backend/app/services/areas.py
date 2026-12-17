"""Names a ward from coordinates, so reports from the same place are always grouped together."""
from ai_engine.duplicate_detection.detector import haversine_meters

WARDS = {
    "Koramangala": (12.9352, 77.6245), "Whitefield": (12.9698, 77.7499), "Jayanagar": (12.9299, 77.5833),
    "Marathahalli": (12.9591, 77.6971), "Electronic City": (12.8458, 77.6604), "Hebbal": (13.0352, 77.5970),
    "Bannerghatta Road": (12.8933, 77.5976), "Rajajinagar": (12.9962, 77.5523),
}
MAX_WARD_DISTANCE_M = 5000


def area_for(lat: float, lon: float, address: str = None) -> str:
    """Nearest modelled ward within 5 km, else the locality part of the address."""
    name, dist = min(((n, haversine_meters(lat, lon, *p)) for n, p in WARDS.items()), key=lambda x: x[1])
    if dist <= MAX_WARD_DISTANCE_M:
        return name
    parts = [p.strip() for p in (address or "").split(",") if p.strip()]
    if len(parts) >= 2:
        return parts[-2]
    return parts[0] if parts else "Other area"
