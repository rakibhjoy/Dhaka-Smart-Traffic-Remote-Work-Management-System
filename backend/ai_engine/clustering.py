"""
AI Engine: K-Means Geo-Clustering for employee residence areas
"""

import logging
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from django.db import transaction
from django.conf import settings

logger = logging.getLogger(__name__)


class GeoClusteringEngine:
    """
    Clusters employee home locations using K-Means algorithm.
    Assigns employees to geo-clusters to minimize commute overlap.
    """

    def __init__(self, n_clusters: int = None):
        self.n_clusters = n_clusters or settings.AI_ENGINE.get('KMEANS_CLUSTERS', 10)
        self.scaler = StandardScaler()
        self.kmeans = None

    def run(self, organization_id: int) -> dict:
        """
        Main entry point: cluster all active employees in an organization.
        Returns summary of clustering results.
        """
        from apps.employees.models import Employee, GeoCluster

        employees = Employee.objects.filter(
            organization_id=organization_id,
            is_active=True,
            home_latitude__isnull=False,
            home_longitude__isnull=False
        ).select_related('user')

        if employees.count() < 2:
            logger.warning(f'Not enough employees with location data for org {organization_id}')
            return {'status': 'error', 'message': 'Not enough employees with location data'}

        employee_list = list(employees)
        coords = np.array([
            [float(e.home_latitude), float(e.home_longitude)]
            for e in employee_list
        ])

        # Determine optimal cluster count
        n_clusters = min(self.n_clusters, len(employee_list) // 2)
        n_clusters = max(n_clusters, 1)

        logger.info(f'Clustering {len(employee_list)} employees into {n_clusters} clusters')

        # Scale coordinates
        coords_scaled = self.scaler.fit_transform(coords)

        # Run K-Means
        self.kmeans = KMeans(
            n_clusters=n_clusters,
            random_state=42,
            n_init=10,
            max_iter=300
        )
        labels = self.kmeans.fit_predict(coords_scaled)

        # Map cluster indices to centers in real coordinates
        cluster_centers = self.scaler.inverse_transform(self.kmeans.cluster_centers_)

        with transaction.atomic():
            # Delete existing clusters for org employees
            old_cluster_ids = employees.values_list('geo_cluster_id', flat=True).distinct()
            GeoCluster.objects.filter(id__in=old_cluster_ids).delete()

            cluster_objects = []
            for i in range(n_clusters):
                cluster_members = [e for e, l in zip(employee_list, labels) if l == i]
                count = len(cluster_members)
                if count == 0:
                    continue

                # Compute density score (relative to largest cluster)
                density = count / len(employee_list)

                # Compute average commute (estimate based on distance from city center)
                dhaka_center = (23.8103, 90.4125)
                avg_lat = np.mean([float(e.home_latitude) for e in cluster_members])
                avg_lon = np.mean([float(e.home_longitude) for e in cluster_members])
                dist_from_center = self._haversine(dhaka_center[0], dhaka_center[1], avg_lat, avg_lon)
                avg_commute = int(10 + dist_from_center * 4)  # rough estimate: 4 min/km

                area_name = self._get_area_name(cluster_centers[i][0], cluster_centers[i][1])

                cluster = GeoCluster.objects.create(
                    name=f'Cluster {i + 1} - {area_name}',
                    area_name=area_name,
                    center_latitude=round(cluster_centers[i][0], 7),
                    center_longitude=round(cluster_centers[i][1], 7),
                    radius_km=self._compute_radius(cluster_members, cluster_centers[i]),
                    density_score=min(density * 2, 1.0),
                    employee_count=count,
                    avg_commute_time_min=avg_commute,
                    traffic_weight=1.0 + density * 0.5
                )
                cluster_objects.append((cluster, cluster_members))

            # Assign employees to clusters
            for cluster, members in cluster_objects:
                for emp in members:
                    emp.geo_cluster = cluster
                Employee.objects.bulk_update(
                    [e for _, members in cluster_objects for e in members],
                    ['geo_cluster']
                )

        return {
            'status': 'success',
            'total_employees': len(employee_list),
            'clusters_created': len(cluster_objects),
            'inertia': float(self.kmeans.inertia_),
        }

    def _haversine(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance in km between two coordinates"""
        R = 6371
        phi1, phi2 = np.radians(lat1), np.radians(lat2)
        dphi = np.radians(lat2 - lat1)
        dlambda = np.radians(lon2 - lon1)
        a = np.sin(dphi / 2) ** 2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlambda / 2) ** 2
        return 2 * R * np.arcsin(np.sqrt(a))

    def _compute_radius(self, members: list, center: np.ndarray) -> float:
        """Compute the radius of a cluster in km"""
        if not members:
            return 2.0
        distances = [
            self._haversine(center[0], center[1], float(e.home_latitude), float(e.home_longitude))
            for e in members
        ]
        return round(max(distances) if distances else 2.0, 2)

    def _get_area_name(self, lat: float, lon: float) -> str:
        """Map coordinates to approximate Dhaka area name"""
        # Dhaka area bounding boxes (approximate)
        areas = [
            ('Uttara', (23.85, 90.35), (23.90, 90.42)),
            ('Mirpur', (23.79, 90.34), (23.85, 90.41)),
            ('Gulshan', (23.77, 90.41), (23.82, 90.44)),
            ('Banani', (23.79, 90.40), (23.80, 90.42)),
            ('Dhanmondi', (23.73, 90.37), (23.77, 90.39)),
            ('Motijheel', (23.72, 90.41), (23.74, 90.43)),
            ('Wari', (23.71, 90.41), (23.73, 90.43)),
            ('Lalbagh', (23.71, 90.38), (23.73, 90.40)),
            ('Mohammadpur', (23.75, 90.35), (23.78, 90.38)),
            ('Rampura', (23.75, 90.43), (23.78, 90.45)),
            ('Bashundhara', (23.81, 90.42), (23.86, 90.47)),
            ('Khilgaon', (23.74, 90.42), (23.77, 90.44)),
            ('Badda', (23.77, 90.43), (23.80, 90.46)),
        ]
        for name, (min_lat, min_lon), (max_lat, max_lon) in areas:
            if min_lat <= lat <= max_lat and min_lon <= lon <= max_lon:
                return name
        return 'Dhaka'
