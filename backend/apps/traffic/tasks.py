"""
Celery tasks for traffic, scheduling, and analytics
"""

import logging
from celery import shared_task
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

logger = logging.getLogger(__name__)


@shared_task(name='apps.traffic.tasks.update_congestion_predictions')
def update_congestion_predictions():
    """Refresh congestion predictions every 5 minutes"""
    from ai_engine import CongestionPredictor
    from django.core.cache import cache

    predictor = CongestionPredictor()
    result = predictor.predict_and_store()

    # Invalidate caches
    cache.delete('live_congestion_data')
    cache.delete('congestion_heatmap')

    # Broadcast to WebSocket clients
    if result.get('alert_areas'):
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            'congestion_updates',
            {
                'type': 'congestion_update',
                'data': {
                    'type': 'alert',
                    'alerts': result['alert_areas'],
                }
            }
        )
        logger.info(f"Congestion alerts sent for {len(result['alert_areas'])} areas")

    return result


@shared_task(name='apps.employees.tasks.refresh_cluster_assignments')
def refresh_cluster_assignments():
    """Re-run K-Means clustering for all organizations"""
    from apps.organizations.models import Organization
    from ai_engine import GeoClusteringEngine

    results = []
    for org in Organization.objects.filter(is_active=True):
        engine = GeoClusteringEngine()
        result = engine.run(org.id)
        results.append({'org': org.name, 'result': result})
        logger.info(f'Clustering updated for {org.name}: {result}')
    return results


@shared_task(name='apps.analytics.tasks.generate_daily_stats')
def generate_daily_stats():
    """Generate daily traffic stats for all areas"""
    from apps.traffic.models import TrafficLog, DailyTrafficStats
    from django.utils import timezone
    import statistics

    today = timezone.localdate()
    areas = TrafficLog.objects.filter(
        recorded_at__date=today
    ).values_list('area_name', flat=True).distinct()

    for area in areas:
        logs = TrafficLog.objects.filter(area_name=area, recorded_at__date=today)
        if not logs.exists():
            continue

        morning = logs.filter(hour_of_day__in=range(7, 11)).values_list('congestion_level', flat=True)
        evening = logs.filter(hour_of_day__in=range(17, 21)).values_list('congestion_level', flat=True)
        all_levels = list(logs.values_list('congestion_level', flat=True))

        avg_morning = float(sum(morning) / len(morning)) if morning else 0
        avg_evening = float(sum(evening) / len(evening)) if evening else 0
        peak = max(all_levels) if all_levels else 0

        DailyTrafficStats.objects.update_or_create(
            date=today,
            area_name=area,
            defaults={
                'avg_morning_congestion': round(avg_morning, 3),
                'avg_evening_congestion': round(avg_evening, 3),
                'peak_congestion': round(float(peak), 3),
            }
        )

    return {'status': 'success', 'areas_processed': len(list(areas))}


@shared_task(name='apps.scheduling.tasks.auto_generate_weekly_schedules')
def auto_generate_weekly_schedules():
    """Auto-generate next week's schedules for all organizations"""
    from apps.organizations.models import Organization
    from ai_engine import SmartScheduleGenerator
    from datetime import date, timedelta

    today = date.today()
    # Next Monday
    days_ahead = 7 - today.weekday()
    next_monday = today + timedelta(days=days_ahead)
    next_friday = next_monday + timedelta(days=4)

    results = []
    for org in Organization.objects.filter(is_active=True):
        generator = SmartScheduleGenerator(org.id)
        result = generator.generate(next_monday, next_friday)
        results.append({'org': org.name, **result})
        logger.info(f'Schedules generated for {org.name}: {result}')

    return results
