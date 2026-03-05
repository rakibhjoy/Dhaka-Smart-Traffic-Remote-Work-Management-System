"""
AI Engine: Impact Simulation Engine
Calculates estimated environmental and congestion impact of remote work policy.
"""

import logging
from django.conf import settings

logger = logging.getLogger(__name__)

# Dhaka-specific constants
AVG_COMMUTE_KM = 12.5          # Average one-way commute distance in Dhaka
FUEL_CONSUMPTION_L_PER_100KM = 8.5  # Average for Dhaka mixed traffic
CO2_PER_LITER_FUEL_KG = 2.31  # kg CO2 per liter petrol
VEHICLES_PER_EMPLOYEE = 0.45   # Not everyone has a car; some share, use rickshaw etc.
ROAD_CAPACITY_FACTOR = 0.0003  # Each vehicle adds ~0.03% congestion


class ImpactSimulator:
    """
    Simulates the traffic and environmental impact of remote work policies.
    Computes: vehicle reduction, fuel saved, CO2 saved, congestion score change.
    """

    def simulate(self, organization_id: int, date_str: str = None) -> dict:
        """
        Simulate impact for an organization on a specific date (or today).
        """
        from apps.employees.models import Employee
        from apps.scheduling.models import WorkSchedule
        from django.utils import timezone
        from datetime import date

        target_date = date.fromisoformat(date_str) if date_str else timezone.localdate()

        employees = Employee.objects.filter(
            organization_id=organization_id, is_active=True
        )
        total = employees.count()

        if total == 0:
            return {'status': 'error', 'message': 'No employees found'}

        office_count = WorkSchedule.objects.filter(
            employee__organization_id=organization_id,
            date=target_date,
            work_mode='office'
        ).count()

        remote_count = total - office_count
        remote_percent = remote_count / total * 100

        # Vehicle calculations
        vehicles_total_without_policy = int(total * VEHICLES_PER_EMPLOYEE)
        vehicles_with_policy = int(office_count * VEHICLES_PER_EMPLOYEE)
        vehicles_saved = vehicles_total_without_policy - vehicles_with_policy

        # Fuel calculations (round trip)
        km_saved = vehicles_saved * AVG_COMMUTE_KM * 2
        fuel_saved_liters = (km_saved / 100) * FUEL_CONSUMPTION_L_PER_100KM

        # CO2 calculations
        co2_saved_kg = fuel_saved_liters * CO2_PER_LITER_FUEL_KG

        # Congestion score change (simplified model)
        baseline_congestion = 0.72  # Dhaka peak hour baseline
        congestion_reduction = vehicles_saved * ROAD_CAPACITY_FACTOR
        new_congestion = max(baseline_congestion - congestion_reduction, 0.0)
        congestion_improvement_pct = (congestion_reduction / baseline_congestion) * 100

        return {
            'status': 'success',
            'date': str(target_date),
            'organization': organization_id,
            'total_employees': total,
            'office_count': office_count,
            'remote_count': remote_count,
            'remote_percent': round(remote_percent, 1),
            'vehicles_total_without_policy': vehicles_total_without_policy,
            'vehicles_with_policy': vehicles_with_policy,
            'vehicles_saved': vehicles_saved,
            'km_saved': round(km_saved, 1),
            'fuel_saved_liters': round(fuel_saved_liters, 2),
            'co2_saved_kg': round(co2_saved_kg, 2),
            'baseline_congestion': round(baseline_congestion, 3),
            'new_congestion': round(new_congestion, 3),
            'congestion_improvement_percent': round(congestion_improvement_pct, 1),
        }

    def simulate_city_wide(self) -> dict:
        """City-wide impact simulation across all organizations."""
        from apps.organizations.models import Organization
        from django.utils import timezone

        today = timezone.localdate()
        orgs = Organization.objects.filter(is_active=True)

        totals = {
            'total_employees': 0,
            'total_office': 0,
            'total_remote': 0,
            'vehicles_saved': 0,
            'fuel_saved_liters': 0.0,
            'co2_saved_kg': 0.0,
            'organizations_tracked': 0,
        }

        for org in orgs:
            result = self.simulate(org.id, str(today))
            if result['status'] == 'success':
                totals['total_employees'] += result['total_employees']
                totals['total_office'] += result['office_count']
                totals['total_remote'] += result['remote_count']
                totals['vehicles_saved'] += result['vehicles_saved']
                totals['fuel_saved_liters'] += result['fuel_saved_liters']
                totals['co2_saved_kg'] += result['co2_saved_kg']
                totals['organizations_tracked'] += 1

        if totals['total_employees']:
            totals['remote_percent'] = round(
                totals['total_remote'] / totals['total_employees'] * 100, 1
            )
            totals['congestion_reduction_percent'] = round(
                totals['vehicles_saved'] * ROAD_CAPACITY_FACTOR * 100 / 0.72, 1
            )

        return {'status': 'success', 'date': str(today), **totals}
