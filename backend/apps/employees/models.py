"""
Employee, GeoCluster, and WorkSchedule models
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class GeoCluster(models.Model):
    """Geographic cluster of employee residences"""
    name = models.CharField(max_length=100)
    area_name = models.CharField(max_length=100, help_text='Dhaka area (e.g., Mirpur-10, Dhanmondi)')
    center_latitude = models.DecimalField(max_digits=10, decimal_places=7)
    center_longitude = models.DecimalField(max_digits=10, decimal_places=7)
    radius_km = models.DecimalField(max_digits=5, decimal_places=2, default=2.0)
    density_score = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text='Employee density score 0-1'
    )
    employee_count = models.PositiveIntegerField(default=0)
    avg_commute_time_min = models.PositiveSmallIntegerField(default=30)
    traffic_weight = models.FloatField(default=1.0, help_text='Traffic multiplier for route optimization')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'geo_clusters'
        ordering = ['-density_score']

    def __str__(self):
        return f'Cluster: {self.area_name} (density: {self.density_score:.2f})'


class Employee(models.Model):
    """Employee profile linked to User account"""
    class WorkMode(models.TextChoices):
        OFFICE = 'office', 'Office'
        REMOTE = 'remote', 'Remote'
        HYBRID = 'hybrid', 'Hybrid'

    class TransportMode(models.TextChoices):
        OWN_CAR = 'own_car', 'Own Car'
        BUS = 'bus', 'Bus/Public Transit'
        RICKSHAW = 'rickshaw', 'Rickshaw/CNG'
        RIDESHARE = 'rideshare', 'Ride Share (Uber/Pathao)'
        BIKE = 'bike', 'Motorbike'
        WALK = 'walk', 'Walk'

    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE, related_name='employee_profile')
    organization = models.ForeignKey('organizations.Organization', on_delete=models.CASCADE, related_name='employees')
    department = models.ForeignKey(
        'organizations.Department', on_delete=models.SET_NULL, null=True, related_name='employees'
    )
    employee_id = models.CharField(max_length=50, unique=True)
    designation = models.CharField(max_length=100)
    home_latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    home_longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    home_area = models.CharField(max_length=100, blank=True)
    geo_cluster = models.ForeignKey(
        GeoCluster, on_delete=models.SET_NULL, null=True, blank=True, related_name='employees'
    )
    preferred_work_mode = models.CharField(max_length=10, choices=WorkMode.choices, default=WorkMode.HYBRID)
    primary_transport = models.CharField(
        max_length=20, choices=TransportMode.choices, default=TransportMode.BUS
    )
    preferred_departure_time = models.TimeField(default='08:30')
    avg_commute_time_min = models.PositiveSmallIntegerField(default=45)
    is_carpool_eligible = models.BooleanField(default=True)
    has_own_vehicle = models.BooleanField(default=False)
    vehicle_seats = models.PositiveSmallIntegerField(default=0)
    joining_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'employees'
        indexes = [
            models.Index(fields=['organization', 'is_active']),
            models.Index(fields=['geo_cluster']),
            models.Index(fields=['department']),
        ]

    def __str__(self):
        return f'{self.user.full_name} ({self.employee_id})'
