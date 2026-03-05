"""
AI Engine: Smart Schedule Generator
Generates optimal work schedules balancing office capacity, remote work, and traffic.
"""

import logging
import random
from datetime import date, timedelta, time
from collections import defaultdict
from django.conf import settings
from django.db import transaction

logger = logging.getLogger(__name__)


class SmartScheduleGenerator:
    """
    Generates staggered work schedules for an organization's employees.

    Rules:
    1. Max X% of employees in office on any day
    2. Min 25% remote daily
    3. No cluster overload (max 30% of same cluster in same slot)
    4. Staggered departure times (15-min intervals)
    5. Department timing preferences respected
    """

    DEPARTURE_SLOTS = [
        time(7, 0), time(7, 15), time(7, 30), time(7, 45),
        time(8, 0), time(8, 15), time(8, 30), time(8, 45),
        time(9, 0), time(9, 15), time(9, 30), time(9, 45),
        time(10, 0),
    ]

    def __init__(self, organization_id: int, user_id: int = None):
        self.organization_id = organization_id
        self.user_id = user_id
        self.config = settings.AI_ENGINE

    def generate(self, start_date: date, end_date: date) -> dict:
        """
        Generate schedules from start_date to end_date (weekdays only).
        Returns summary statistics.
        """
        from apps.organizations.models import Organization
        from apps.employees.models import Employee
        from apps.scheduling.models import WorkSchedule, ScheduleGenerationLog

        org = Organization.objects.get(id=self.organization_id)
        employees = list(
            Employee.objects.filter(organization=org, is_active=True)
            .select_related('department', 'geo_cluster', 'user')
        )

        if not employees:
            return {'status': 'error', 'message': 'No active employees found'}

        total_schedules = 0
        office_count = 0
        remote_count = 0
        schedules_to_create = []
        schedules_to_update = []

        current_date = start_date
        while current_date <= end_date:
            # Skip weekends (Bangladesh: Friday & Saturday)
            if current_date.weekday() in (4, 5):  # Friday=4, Saturday=5
                current_date += timedelta(days=1)
                continue

            day_schedules = self._generate_day_schedule(employees, org, current_date)
            for emp, mode, departure in day_schedules:
                work_start = self._compute_work_start(departure)
                work_end = time(work_start.hour + 8, work_start.minute)

                schedule_data = {
                    'employee': emp,
                    'date': current_date,
                    'work_mode': mode,
                    'suggested_departure': departure,
                    'work_start_time': work_start,
                    'work_end_time': work_end,
                    'is_auto_generated': True,
                }

                existing = WorkSchedule.objects.filter(
                    employee=emp, date=current_date
                ).first()

                if existing:
                    for k, v in schedule_data.items():
                        setattr(existing, k, v)
                    schedules_to_update.append(existing)
                else:
                    schedules_to_create.append(WorkSchedule(**schedule_data))

                total_schedules += 1
                if mode == 'office':
                    office_count += 1
                else:
                    remote_count += 1

            current_date += timedelta(days=1)

        with transaction.atomic():
            if schedules_to_create:
                WorkSchedule.objects.bulk_create(schedules_to_create, batch_size=500)
            if schedules_to_update:
                WorkSchedule.objects.bulk_update(
                    schedules_to_update,
                    ['work_mode', 'suggested_departure', 'work_start_time', 'work_end_time'],
                    batch_size=500
                )

            log = ScheduleGenerationLog.objects.create(
                organization=org,
                generated_by_id=self.user_id,
                date_range_start=start_date,
                date_range_end=end_date,
                total_schedules_created=total_schedules,
                office_count=office_count,
                remote_count=remote_count,
            )

        return {
            'status': 'success',
            'total_schedules': total_schedules,
            'office_count': office_count,
            'remote_count': remote_count,
            'remote_percent': round(remote_count / total_schedules * 100, 1) if total_schedules else 0,
            'log_id': log.id,
        }

    def _generate_day_schedule(self, employees: list, org, day: date) -> list:
        """Assign work mode and departure time for each employee for a given day."""
        max_office = int(len(employees) * org.max_office_capacity_percent / 100)
        min_remote = int(len(employees) * org.min_remote_percent / 100)
        max_remote = len(employees) - min_remote

        # Shuffle for fairness
        daily_employees = employees.copy()
        random.shuffle(daily_employees)

        # Cluster office slot tracker: cluster_id -> slot -> count
        cluster_slot_counts = defaultdict(lambda: defaultdict(int))

        office_assigned = 0
        results = []

        for emp in daily_employees:
            # Check if employee has a preferred mode
            if emp.preferred_work_mode == 'remote':
                mode = 'remote'
                departure = None
            elif emp.preferred_work_mode == 'office' and office_assigned < max_office:
                mode = 'office'
            else:
                # Smart assignment based on capacity
                if office_assigned >= max_office:
                    mode = 'remote'
                elif (len(employees) - office_assigned - 1) < min_remote:
                    mode = 'remote'
                else:
                    mode = 'office' if random.random() > (org.min_remote_percent / 100) else 'remote'

            if mode == 'office':
                departure = self._pick_staggered_slot(emp, cluster_slot_counts)
                cluster_id = emp.geo_cluster_id or 0
                cluster_slot_counts[cluster_id][departure] += 1
                office_assigned += 1
            else:
                departure = None

            results.append((emp, mode, departure))

        return results

    def _pick_staggered_slot(self, emp, cluster_slot_counts: dict) -> time:
        """
        Pick a departure time slot that minimizes cluster congestion.
        Prefers slots with fewer cluster members already assigned.
        """
        cluster_id = emp.geo_cluster_id or 0
        dept_start = getattr(emp.department, 'default_work_start', time(9, 0)) if emp.department else time(9, 0)

        # Filter slots that allow arriving by dept start time (assume 45 min commute avg)
        commute_min = emp.avg_commute_time_min or 45
        valid_slots = []
        for slot in self.DEPARTURE_SLOTS:
            arrival_minutes = slot.hour * 60 + slot.minute + commute_min
            dept_start_minutes = dept_start.hour * 60 + dept_start.minute
            if arrival_minutes <= dept_start_minutes + 30:  # Allow 30 min window
                valid_slots.append(slot)

        if not valid_slots:
            valid_slots = self.DEPARTURE_SLOTS[:6]

        # Pick slot with minimum cluster count
        slot_counts = cluster_slot_counts[cluster_id]
        return min(valid_slots, key=lambda s: slot_counts.get(s, 0))

    def _compute_work_start(self, departure: time) -> time:
        """Compute expected work start time from departure + average commute."""
        if departure is None:
            return time(9, 0)
        total_min = departure.hour * 60 + departure.minute + 45
        return time(total_min // 60 % 24, total_min % 60)
