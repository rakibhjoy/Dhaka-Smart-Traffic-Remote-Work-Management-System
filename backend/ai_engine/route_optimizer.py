"""
AI Engine: Dijkstra/A* Route Optimization with traffic weighting
"""

import heapq
import math
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class RouteOptimizer:
    """
    Implements A* pathfinding on the road network graph.
    Traffic congestion is used as edge weight multiplier.
    Returns primary route and up to 2 alternative routes.
    """

    def __init__(self):
        self._graph = None
        self._nodes = None

    def find_routes(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        num_alternatives: int = 2
    ) -> dict:
        """
        Find primary and alternative routes from origin to destination.
        Returns list of routes with distance, time, and waypoints.
        """
        self._load_graph()

        if not self._nodes:
            return self._fallback_route(origin_lat, origin_lon, dest_lat, dest_lon)

        # Find nearest nodes to origin and destination
        origin_node = self._nearest_node(origin_lat, origin_lon)
        dest_node = self._nearest_node(dest_lat, dest_lon)

        if origin_node is None or dest_node is None:
            return self._fallback_route(origin_lat, origin_lon, dest_lat, dest_lon)

        routes = []

        # Primary route (A*)
        primary = self._astar(origin_node, dest_node)
        if primary:
            routes.append(primary)

        # Alternative routes (penalize used edges)
        for i in range(num_alternatives):
            if len(routes) > 0:
                excluded_edges = set()
                for r in routes:
                    path = r.get('node_path', [])
                    for j in range(len(path) - 1):
                        excluded_edges.add((path[j], path[j + 1]))
                alt = self._astar(origin_node, dest_node, excluded_edges=excluded_edges)
                if alt and alt['total_time_min'] < primary['total_time_min'] * 2:
                    routes.append(alt)

        return {
            'status': 'success',
            'origin': {'lat': origin_lat, 'lon': origin_lon},
            'destination': {'lat': dest_lat, 'lon': dest_lon},
            'routes': routes,
        }

    def _astar(self, origin_id: int, dest_id: int, excluded_edges: set = None) -> Optional[dict]:
        """
        A* algorithm with traffic-weighted edge costs.
        Heuristic: Haversine distance to destination.
        """
        from apps.traffic.models import RouteNode

        if excluded_edges is None:
            excluded_edges = set()

        dest_node = self._nodes.get(dest_id)
        if not dest_node:
            return None

        # Priority queue: (f_score, node_id)
        open_set = [(0, origin_id)]
        came_from = {}
        g_score = {origin_id: 0.0}
        f_score = {origin_id: self._heuristic(origin_id, dest_id)}
        visited = set()

        while open_set:
            _, current = heapq.heappop(open_set)

            if current in visited:
                continue
            visited.add(current)

            if current == dest_id:
                return self._reconstruct_path(came_from, current, g_score)

            for neighbor_id, edge in self._graph.get(current, {}).items():
                if (current, neighbor_id) in excluded_edges:
                    continue
                if neighbor_id in visited:
                    continue

                tentative_g = g_score[current] + edge['weight']

                if tentative_g < g_score.get(neighbor_id, float('inf')):
                    came_from[neighbor_id] = current
                    g_score[neighbor_id] = tentative_g
                    f = tentative_g + self._heuristic(neighbor_id, dest_id)
                    f_score[neighbor_id] = f
                    heapq.heappush(open_set, (f, neighbor_id))

        return None  # No path found

    def _reconstruct_path(self, came_from: dict, current: int, g_score: dict) -> dict:
        """Reconstruct path and compute route metrics."""
        path = []
        while current in came_from:
            path.append(current)
            current = came_from[current]
        path.append(current)
        path.reverse()

        total_distance = 0.0
        total_time = 0.0
        waypoints = []

        for i, node_id in enumerate(path):
            node = self._nodes.get(node_id, {})
            waypoints.append({
                'id': node_id,
                'name': node.get('name', ''),
                'lat': node.get('lat', 0),
                'lon': node.get('lon', 0),
            })
            if i > 0:
                prev_id = path[i - 1]
                edge = self._graph.get(prev_id, {}).get(node_id, {})
                total_distance += edge.get('distance', 0)
                total_time += edge.get('weight', 0)

        congestion_level = min(total_time / max(total_distance * 2, 1) - 0.5, 1.0)
        congestion_level = max(congestion_level, 0.0)

        return {
            'node_path': path,
            'waypoints': waypoints,
            'total_distance_km': round(total_distance, 2),
            'total_time_min': round(total_time, 1),
            'congestion_level': round(congestion_level, 2),
            'congestion_label': self._congestion_label(congestion_level),
        }

    def _heuristic(self, node_id: int, dest_id: int) -> float:
        """A* heuristic: Haversine distance (in minutes assuming 30 km/h avg)"""
        node = self._nodes.get(node_id)
        dest = self._nodes.get(dest_id)
        if not node or not dest:
            return 0
        dist = self._haversine(node['lat'], node['lon'], dest['lat'], dest['lon'])
        return (dist / 30) * 60  # convert to minutes

    def _nearest_node(self, lat: float, lon: float) -> Optional[int]:
        """Find the closest route node to given coordinates."""
        min_dist = float('inf')
        nearest = None
        for node_id, node in self._nodes.items():
            dist = self._haversine(lat, lon, node['lat'], node['lon'])
            if dist < min_dist:
                min_dist = dist
                nearest = node_id
        return nearest

    def _load_graph(self):
        """Load route graph from database into memory."""
        from apps.traffic.models import RouteNode, RouteEdge

        self._nodes = {
            n.id: {'name': n.name, 'lat': float(n.latitude), 'lon': float(n.longitude)}
            for n in RouteNode.objects.all()
        }

        self._graph = {}
        for edge in RouteEdge.objects.filter(is_active=True).select_related('from_node', 'to_node'):
            if edge.from_node_id not in self._graph:
                self._graph[edge.from_node_id] = {}
            self._graph[edge.from_node_id][edge.to_node_id] = {
                'distance': edge.distance_km,
                'weight': edge.weighted_time,
            }

    def _haversine(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        R = 6371
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return 2 * R * math.asin(math.sqrt(a))

    def _congestion_label(self, level: float) -> str:
        if level >= 0.75:
            return 'high'
        elif level >= 0.50:
            return 'medium'
        return 'low'

    def _fallback_route(self, olat, olon, dlat, dlon) -> dict:
        """Return a simple straight-line fallback when no graph data exists."""
        dist = self._haversine(olat, olon, dlat, dlon)
        return {
            'status': 'fallback',
            'origin': {'lat': olat, 'lon': olon},
            'destination': {'lat': dlat, 'lon': dlon},
            'routes': [{
                'waypoints': [
                    {'lat': olat, 'lon': olon, 'name': 'Origin'},
                    {'lat': dlat, 'lon': dlon, 'name': 'Destination'},
                ],
                'total_distance_km': round(dist, 2),
                'total_time_min': round((dist / 20) * 60, 1),
                'congestion_level': 0.5,
                'congestion_label': 'medium',
            }]
        }
