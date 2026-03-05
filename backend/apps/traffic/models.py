"""
Traffic, Congestion, and Route models
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class TrafficLog(models.Model):
    """Historical traffic measurements by area and time"""
    area_name = models.CharField(max_length=100)
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    road_segment = models.CharField(max_length=200, blank=True)
    congestion_level = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text='Congestion level 0.0 (free flow) to 1.0 (standstill)'
    )
    speed_kmh = models.FloatField(default=0.0)
    vehicle_count = models.PositiveIntegerField(default=0)
    recorded_at = models.DateTimeField(db_index=True)
    day_of_week = models.SmallIntegerField(help_text='0=Monday, 6=Sunday')
    hour_of_day = models.SmallIntegerField()
    is_peak_hour = models.BooleanField(default=False)
    weather_condition = models.CharField(max_length=50, blank=True)
    source = models.CharField(max_length=50, default='sensor', help_text='sensor/api/manual')

    class Meta:
        db_table = 'traffic_logs'
        ordering = ['-recorded_at']
        indexes = [
            models.Index(fields=['area_name', 'recorded_at']),
            models.Index(fields=['hour_of_day', 'day_of_week']),
            models.Index(fields=['is_peak_hour']),
        ]

    def __str__(self):
        return f'{self.area_name} - {self.congestion_level:.2f} @ {self.recorded_at}'


class CongestionPrediction(models.Model):
    """AI-generated congestion predictions"""
    class Severity(models.TextChoices):
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'
        CRITICAL = 'critical', 'Critical'

    area_name = models.CharField(max_length=100)
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    predicted_congestion = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )
    severity = models.CharField(max_length=10, choices=Severity.choices, default=Severity.LOW)
    prediction_for = models.DateTimeField(help_text='The datetime this prediction is for')
    predicted_at = models.DateTimeField(auto_now_add=True)
    model_version = models.CharField(max_length=20, default='1.0')
    confidence_score = models.FloatField(default=0.0)
    is_alert_sent = models.BooleanField(default=False)

    class Meta:
        db_table = 'congestion_predictions'
        ordering = ['-predicted_at']
        indexes = [
            models.Index(fields=['area_name', 'prediction_for']),
            models.Index(fields=['severity']),
        ]

    def __str__(self):
        return f'{self.area_name} - {self.severity} @ {self.prediction_for}'


class RouteNode(models.Model):
    """Graph node for route optimization"""
    name = models.CharField(max_length=100)
    area = models.CharField(max_length=100)
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    node_type = models.CharField(
        max_length=20,
        choices=[('intersection', 'Intersection'), ('landmark', 'Landmark'), ('transit', 'Transit Hub')],
        default='intersection'
    )

    class Meta:
        db_table = 'route_nodes'

    def __str__(self):
        return f'{self.name} ({self.area})'


class RouteEdge(models.Model):
    """Graph edge connecting route nodes"""
    from_node = models.ForeignKey(RouteNode, on_delete=models.CASCADE, related_name='outgoing_edges')
    to_node = models.ForeignKey(RouteNode, on_delete=models.CASCADE, related_name='incoming_edges')
    distance_km = models.FloatField()
    base_time_min = models.FloatField(help_text='Base travel time in minutes (no traffic)')
    current_congestion = models.FloatField(default=0.0)
    road_type = models.CharField(
        max_length=20,
        choices=[('highway', 'Highway'), ('arterial', 'Arterial'), ('local', 'Local')],
        default='arterial'
    )
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'route_edges'
        unique_together = ['from_node', 'to_node']

    @property
    def weighted_time(self):
        """Travel time considering current congestion"""
        congestion_multiplier = 1 + (self.current_congestion * 3)
        return self.base_time_min * congestion_multiplier

    def __str__(self):
        return f'{self.from_node.name} → {self.to_node.name} ({self.distance_km:.1f}km)'


class DailyTrafficStats(models.Model):
    """Aggregated daily traffic statistics"""
    date = models.DateField()
    area_name = models.CharField(max_length=100)
    avg_morning_congestion = models.FloatField(default=0.0)
    avg_evening_congestion = models.FloatField(default=0.0)
    peak_congestion = models.FloatField(default=0.0)
    peak_hour = models.SmallIntegerField(default=8)
    total_vehicles_estimated = models.PositiveIntegerField(default=0)
    remote_work_percent = models.FloatField(default=0.0)
    vehicles_saved = models.PositiveIntegerField(default=0)
    co2_saved_kg = models.FloatField(default=0.0)
    fuel_saved_liters = models.FloatField(default=0.0)

    class Meta:
        db_table = 'daily_traffic_stats'
        unique_together = ['date', 'area_name']
        ordering = ['-date']

    def __str__(self):
        return f'{self.area_name} - {self.date}'
