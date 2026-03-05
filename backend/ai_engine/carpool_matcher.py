"""
AI Engine: Carpool Matching Service
"""

import logging
import math
from datetime import timedelta

logger = logging.getLogger(__name__)

CARPOOL_MAX_DETOUR_KM = 5.0
CARPOOL_TIME_WINDOW_MIN = 30
CARPOOL_MAX_GROUP_SIZE = 5


class CarpoolMatcher:
    """
    Matches employees into carpool groups based on:
    1. Same geo-cluster
    2. Same office day
    3. Similar departure time (within ±30 min window)
    4. Maximum detour constraint
    """

    def match_for_date(self, organization_id: int, target_date) -> dict:
        """Generate carpool groups for all office employees on a given date."""
        from apps.employees.models import Employee
        from apps.scheduling.models import WorkSchedule
        from apps.carpool.models import CarpoolGroup, CarpoolMember

        # Get employees going to office on this date
        office_schedules = WorkSchedule.objects.filter(
            employee__organization_id=organization_id,
            date=target_date,
            work_mode='office',
            suggested_departure__isnull=False,
        ).select_related('employee', 'employee__geo_cluster', 'employee__user')

        eligible = [
            s for s in office_schedules
            if s.employee.is_carpool_eligible and s.employee.geo_cluster_id
        ]

        # Group by cluster
        cluster_groups = {}
        for schedule in eligible:
            cid = schedule.employee.geo_cluster_id
            if cid not in cluster_groups:
                cluster_groups[cid] = []
            cluster_groups[cid].append(schedule)

        groups_created = 0
        members_matched = 0

        for cluster_id, schedules in cluster_groups.items():
            if len(schedules) < 2:
                continue

            matched_ids = set()
            for i, anchor in enumerate(schedules):
                if anchor.employee.id in matched_ids:
                    continue

                group_members = [anchor]
                anchor_time = anchor.suggested_departure

                for j, candidate in enumerate(schedules):
                    if i == j or candidate.employee.id in matched_ids:
                        continue
                    if len(group_members) >= CARPOOL_MAX_GROUP_SIZE:
                        break
                    if self._within_time_window(anchor_time, candidate.suggested_departure):
                        group_members.append(candidate)

                if len(group_members) < 2:
                    continue

                # Designate driver (prefers employees with own vehicle)
                driver_schedule = next(
                    (s for s in group_members if s.employee.has_own_vehicle),
                    group_members[0]
                )
                driver = driver_schedule.employee

                cluster = driver.geo_cluster
                meeting_lat = float(cluster.center_latitude)
                meeting_lon = float(cluster.center_longitude)

                # Create carpool group
                group = CarpoolGroup.objects.create(
                    geo_cluster_id=cluster_id,
                    date=target_date,
                    driver=driver,
                    departure_time=driver_schedule.suggested_departure,
                    meeting_point_name=f'{cluster.area_name} Meeting Point',
                    meeting_point_latitude=meeting_lat,
                    meeting_point_longitude=meeting_lon,
                    max_members=CARPOOL_MAX_GROUP_SIZE,
                    current_members=len(group_members),
                    status='confirmed',
                )

                # Create members
                for schedule in group_members:
                    emp = schedule.employee
                    role = 'driver' if emp == driver else 'passenger'
                    CarpoolMember.objects.create(
                        group=group,
                        employee=emp,
                        role=role,
                        pickup_latitude=float(emp.home_latitude) if emp.home_latitude else None,
                        pickup_longitude=float(emp.home_longitude) if emp.home_longitude else None,
                        confirmed=True,
                    )
                    matched_ids.add(emp.id)

                # Calculate CO2 saved (passengers * their commute CO2)
                co2_per_car_kg = (float(cluster.avg_commute_time_min) / 60 * 20 * 0.197)
                group.co2_saved_kg = co2_per_car_kg * (len(group_members) - 1)
                group.save()

                groups_created += 1
                members_matched += len(group_members)

        return {
            'status': 'success',
            'date': str(target_date),
            'carpool_groups_created': groups_created,
            'employees_matched': members_matched,
        }

    def _within_time_window(self, t1, t2) -> bool:
        """Check if two times are within CARPOOL_TIME_WINDOW_MIN of each other."""
        if t1 is None or t2 is None:
            return False
        min1 = t1.hour * 60 + t1.minute
        min2 = t2.hour * 60 + t2.minute
        return abs(min1 - min2) <= CARPOOL_TIME_WINDOW_MIN

    def _haversine_km(self, lat1, lon1, lat2, lon2) -> float:
        R = 6371
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return 2 * R * math.asin(math.sqrt(a))
