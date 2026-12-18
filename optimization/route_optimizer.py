"""
Route optimization using Google OR-Tools, with a nearest-neighbor fallback.

Distances are straight-line (haversine). The route is open: it starts at the worker's last known
location (or at whichever stop is best when that is unknown) and ends at the last stop.
"""
import logging
import math
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

AVG_SPEED_KMH = 30      # assumed city driving speed
MINUTES_PER_STOP = 20   # assumed cleaning time per stop


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin(math.radians(lat2 - lat1) / 2) ** 2
         + math.cos(phi1) * math.cos(phi2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def build_distance_matrix(locations: List[Dict]) -> List[List[int]]:
    """Distances in metres between every pair of locations."""
    return [[0 if i == j else int(haversine_km(a["lat"], a["lon"], b["lat"], b["lon"]) * 1000)
             for j, b in enumerate(locations)] for i, a in enumerate(locations)]


def _path_km(start: Optional[Dict], stops: List[Dict]) -> float:
    points = ([start] if start else []) + stops
    return sum(haversine_km(a["lat"], a["lon"], b["lat"], b["lon"]) for a, b in zip(points, points[1:]))


def _solve_ortools(start: Optional[Dict], stops: List[Dict], seconds: int) -> Optional[List[Dict]]:
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2

    n = len(stops)
    matrix = build_distance_matrix(stops)
    from_start = [int(haversine_km(start["lat"], start["lon"], s["lat"], s["lon"]) * 1000) if start else 0
                  for s in stops]
    # Node 0 is the start. Going back to it costs nothing, which makes the route open-ended.
    full = [[0] + from_start] + [[0] + row for row in matrix]

    manager = pywrapcp.RoutingIndexManager(n + 1, 1, 0)
    routing = pywrapcp.RoutingModel(manager)
    cb = routing.RegisterTransitCallback(
        lambda i, j: full[manager.IndexToNode(i)][manager.IndexToNode(j)])
    routing.SetArcCostEvaluatorOfAllVehicles(cb)
    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    if n > 3:
        params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    params.time_limit.seconds = seconds
    solution = routing.SolveWithParameters(params)
    if not solution:
        return None
    ordered, index = [], routing.Start(0)
    while not routing.IsEnd(index):
        node = manager.IndexToNode(index)
        if node:
            ordered.append(stops[node - 1])
        index = solution.Value(routing.NextVar(index))
    return ordered


def _nearest_neighbor(start: Optional[Dict], stops: List[Dict]) -> List[Dict]:
    left, ordered = list(stops), []
    current = start or left[0]
    while left:
        nxt = min(left, key=lambda s: haversine_km(current["lat"], current["lon"], s["lat"], s["lon"]))
        ordered.append(nxt)
        left.remove(nxt)
        current = nxt
    return ordered


def optimize_route(worker_location: Optional[Dict], complaint_locations: List[Dict],
                   time_limit_seconds: int = 2) -> Dict:
    if not complaint_locations:
        return {"error": "No complaint locations provided"}

    method = "ortools"
    try:
        ordered = _solve_ortools(worker_location, complaint_locations, time_limit_seconds)
    except Exception as e:
        logger.warning("OR-Tools unavailable (%s), using nearest-neighbor order", e)
        ordered = None
    if not ordered:
        ordered, method = _nearest_neighbor(worker_location, complaint_locations), "nearest_neighbor"

    km = _path_km(worker_location, ordered)
    given_km = _path_km(worker_location, complaint_locations)
    route, previous = [], worker_location
    for i, s in enumerate(ordered, 1):
        leg = haversine_km(previous["lat"], previous["lon"], s["lat"], s["lon"]) if previous else 0.0
        route.append({
            "stop_order": i,
            "complaint_id": s.get("complaint_id", s.get("id")),
            "lat": s["lat"], "lon": s["lon"],
            "priority": s.get("priority", "medium"),
            "address": s.get("address"),
            "leg_km": round(leg, 2),
        })
        previous = s
    return {
        "route": route,
        "start": worker_location,
        "total_distance_km": round(km, 2),
        "unoptimized_distance_km": round(given_km, 2),
        # Share of distance saved compared with visiting the stops in the order they were given
        "efficiency_score": round(max(0.0, (1 - km / given_km) * 100), 1) if given_km > 0 else 0.0,
        "estimated_minutes": round(km / AVG_SPEED_KMH * 60) + len(route) * MINUTES_PER_STOP,
        "num_stops": len(route),
        "method": method,
    }
