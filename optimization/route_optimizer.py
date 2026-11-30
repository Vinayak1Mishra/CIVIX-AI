"""
Route optimization using Google OR-Tools or nearest-neighbor fallback.
"""
import numpy as np
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    R = 6371
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((lat2 - lat1) * np.pi / 360) ** 2 + np.cos(phi1) * np.cos(phi2) * np.sin(
        (lon2 - lon1) * np.pi / 360) ** 2
    return R * 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))


def build_distance_matrix(locations: List[Dict]) -> List[List[int]]:
    n = len(locations)
    matrix = []
    for i in range(n):
        row = []
        for j in range(n):
            if i == j:
                row.append(0)
            else:
                d = haversine_km(locations[i]["lat"], locations[i]["lon"],
                                 locations[j]["lat"], locations[j]["lon"])
                row.append(int(d * 1000))
        matrix.append(row)
    return matrix


def optimize_route(worker_location: Dict, complaint_locations: List[Dict],
                   max_route_km: float = 50.0) -> Dict:
    if not complaint_locations:
        return {"error": "No complaint locations provided"}

    all_locations = [worker_location] + complaint_locations
    n = len(all_locations)

    if n <= 2:
        stop = complaint_locations[0]
        dist = haversine_km(worker_location["lat"], worker_location["lon"],
                            stop["lat"], stop["lon"])
        return {
            "route": [{"stop_order": 1,
                       "complaint_id": stop.get("complaint_id", stop.get("id")),
                       "lat": stop["lat"], "lon": stop["lon"]}],
            "total_distance_km": round(dist, 2),
            "estimated_minutes": int(dist / 0.5 * 60),
            "num_stops": 1,
            "efficiency_score": 100.0,
            "method": "direct"
        }

    try:
        from ortools.constraint_solver import routing_enums_pb2, pywrapcp

        distance_matrix = build_distance_matrix(all_locations)
        manager = pywrapcp.RoutingIndexManager(n, 1, 0)
        routing = pywrapcp.RoutingModel(manager)

        def distance_callback(from_idx, to_idx):
            return distance_matrix[manager.IndexToNode(from_idx)][manager.IndexToNode(to_idx)]

        transit_cb = routing.RegisterTransitCallback(distance_callback)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_cb)
        routing.AddDimension(transit_cb, 0, int(max_route_km * 1000), True, "Distance")

        params = pywrapcp.DefaultRoutingSearchParameters()
        params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        params.time_limit.seconds = 10

        solution = routing.SolveWithParameters(params)
        if not solution:
            return _fallback_route(worker_location, complaint_locations)

        route_stops = []
        total_distance = 0
        index = routing.Start(0)
        order = 0
        while not routing.IsEnd(index):
            node = manager.IndexToNode(index)
            if node > 0:
                s = complaint_locations[node - 1]
                route_stops.append({
                    "stop_order": order + 1,
                    "complaint_id": s.get("complaint_id", s.get("id")),
                    "lat": s["lat"], "lon": s["lon"],
                    "priority": s.get("priority", "medium")
                })
                order += 1
            prev = index
            index = solution.Value(routing.NextVar(index))
            total_distance += routing.GetArcCostForVehicle(prev, index, 0)

        total_km = total_distance / 1000
        return {
            "route": route_stops,
            "total_distance_km": round(total_km, 2),
            "estimated_minutes": int(total_km / 30 * 60) + len(route_stops) * 20,
            "num_stops": len(route_stops),
            "efficiency_score": 85.0,
            "method": "ortools"
        }

    except ImportError:
        logger.warning("OR-Tools not installed, using nearest-neighbor fallback")
        return _fallback_route(worker_location, complaint_locations)
    except Exception as e:
        logger.error(f"OR-Tools error: {e}")
        return _fallback_route(worker_location, complaint_locations)


def _fallback_route(worker_location: Dict, complaint_locations: List[Dict]) -> Dict:
    unvisited = list(complaint_locations)
    current = worker_location
    route = []
    total_dist = 0.0

    while unvisited:
        nearest = min(unvisited, key=lambda s: haversine_km(
            current["lat"], current["lon"], s["lat"], s["lon"]))
        d = haversine_km(current["lat"], current["lon"], nearest["lat"], nearest["lon"])
        total_dist += d
        route.append({
            "stop_order": len(route) + 1,
            "complaint_id": nearest.get("complaint_id", nearest.get("id")),
            "lat": nearest["lat"], "lon": nearest["lon"]
        })
        current = nearest
        unvisited.remove(nearest)

    return {
        "route": route,
        "total_distance_km": round(total_dist, 2),
        "estimated_minutes": int(total_dist / 30 * 60) + len(route) * 20,
        "num_stops": len(route),
        "efficiency_score": 70.0,
        "method": "nearest_neighbor_fallback"
    }
