"""
AI Engine: Congestion Prediction using time-series analysis
"""

import logging
import numpy as np
from datetime import datetime, timedelta
from django.utils import timezone
from django.conf import settings

logger = logging.getLogger(__name__)


class CongestionPredictor:
    """
    Predicts congestion levels for the next N hours based on historical patterns.
    Uses weighted moving average + time-of-day patterns.
    """

    PEAK_HOURS_MORNING = range(7, 10)   # 7am - 10am
    PEAK_HOURS_EVENING = range(17, 20)  # 5pm - 8pm

    def __init__(self):
        self.prediction_horizon = settings.AI_ENGINE.get('PREDICTION_HORIZON_HOURS', 2)
        self.high_threshold = settings.AI_ENGINE.get('CONGESTION_THRESHOLD_HIGH', 0.75)
        self.medium_threshold = settings.AI_ENGINE.get('CONGESTION_THRESHOLD_MEDIUM', 0.50)

    def predict_and_store(self) -> dict:
        """
        Generate congestion predictions for the next N hours for all tracked areas.
        Stores results in CongestionPrediction table.
        """
        from apps.traffic.models import TrafficLog, CongestionPrediction

        now = timezone.now()
        areas = TrafficLog.objects.values_list('area_name', flat=True).distinct()

        created_count = 0
        alert_areas = []

        for area in areas:
            for hours_ahead in range(1, self.prediction_horizon + 1):
                prediction_time = now + timedelta(hours=hours_ahead)
                predicted_level = self._predict_for_area(area, prediction_time)
                severity = self._get_severity(predicted_level)
                confidence = self._compute_confidence(area, prediction_time)

                # Get representative coordinates for area
                coords = TrafficLog.objects.filter(area_name=area).values(
                    'latitude', 'longitude'
                ).first() or {'latitude': 23.8103, 'longitude': 90.4125}

                CongestionPrediction.objects.update_or_create(
                    area_name=area,
                    prediction_for=prediction_time.replace(minute=0, second=0, microsecond=0),
                    defaults={
                        'latitude': coords['latitude'],
                        'longitude': coords['longitude'],
                        'predicted_congestion': predicted_level,
                        'severity': severity,
                        'confidence_score': confidence,
                        'model_version': '1.1',
                        'is_alert_sent': False,
                    }
                )
                created_count += 1

                if severity in ('high', 'critical') and not self._alert_already_sent(area, prediction_time):
                    alert_areas.append({'area': area, 'severity': severity, 'time': prediction_time})

        return {
            'status': 'success',
            'predictions_created': created_count,
            'alert_areas': alert_areas,
        }

    def _predict_for_area(self, area_name: str, target_time: datetime) -> float:
        """
        Predict congestion for a specific area at a specific time.
        Uses weighted average of historical data for same hour/day pattern.
        """
        from apps.traffic.models import TrafficLog

        hour = target_time.hour
        day_of_week = target_time.weekday()

        # Get last 4 weeks of same time slot data
        four_weeks_ago = timezone.now() - timedelta(weeks=4)
        historical = TrafficLog.objects.filter(
            area_name=area_name,
            hour_of_day=hour,
            day_of_week=day_of_week,
            recorded_at__gte=four_weeks_ago,
        ).values_list('congestion_level', 'recorded_at').order_by('-recorded_at')

        if not historical:
            return self._time_of_day_baseline(hour)

        levels = [float(lvl) for lvl, _ in historical]

        # Weighted moving average (more recent = higher weight)
        if len(levels) == 1:
            base_prediction = levels[0]
        else:
            weights = np.linspace(1.0, 2.0, len(levels))[::-1]
            base_prediction = float(np.average(levels, weights=weights))

        # Apply time-of-day adjustment
        tod_factor = self._time_of_day_factor(hour)
        prediction = base_prediction * tod_factor

        # Add small variance
        prediction = min(max(prediction + np.random.normal(0, 0.03), 0.0), 1.0)
        return round(prediction, 3)

    def _time_of_day_baseline(self, hour: int) -> float:
        """Baseline congestion estimate by hour of day for Dhaka"""
        baselines = {
            0: 0.05, 1: 0.04, 2: 0.03, 3: 0.03, 4: 0.04, 5: 0.08,
            6: 0.20, 7: 0.55, 8: 0.75, 9: 0.65, 10: 0.45, 11: 0.40,
            12: 0.50, 13: 0.45, 14: 0.40, 15: 0.48, 16: 0.60, 17: 0.72,
            18: 0.80, 19: 0.70, 20: 0.50, 21: 0.35, 22: 0.20, 23: 0.10,
        }
        return baselines.get(hour, 0.3)

    def _time_of_day_factor(self, hour: int) -> float:
        """Multiplier based on peak/off-peak hours"""
        if hour in self.PEAK_HOURS_MORNING or hour in self.PEAK_HOURS_EVENING:
            return 1.15
        if hour in range(10, 17):
            return 0.95
        return 0.85

    def _get_severity(self, level: float) -> str:
        if level >= 0.85:
            return 'critical'
        elif level >= self.high_threshold:
            return 'high'
        elif level >= self.medium_threshold:
            return 'medium'
        return 'low'

    def _compute_confidence(self, area_name: str, target_time: datetime) -> float:
        """Compute prediction confidence based on data availability"""
        from apps.traffic.models import TrafficLog
        count = TrafficLog.objects.filter(
            area_name=area_name,
            hour_of_day=target_time.hour,
        ).count()
        # More data = higher confidence, cap at 0.95
        return min(0.50 + (count / 100) * 0.45, 0.95)

    def _alert_already_sent(self, area_name: str, prediction_time: datetime) -> bool:
        from apps.traffic.models import CongestionPrediction
        return CongestionPrediction.objects.filter(
            area_name=area_name,
            prediction_for__date=prediction_time.date(),
            is_alert_sent=True
        ).exists()
