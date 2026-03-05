"""
Carpool Group and Member models
"""

from django.db import models


class CarpoolGroup(models.Model):
    """A carpool group for a specific day"""
    class Status(models.TextChoices):
        FORMING = 'forming', 'Forming'
        CONFIRMED = 'confirmed', 'Confirmed'
        ACTIVE = 'active', 'Active (In Progress)'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    geo_cluster = models.ForeignKey(
        'employees.GeoCluster', on_delete=models.SET_NULL, null=True, related_name='carpool_groups'
    )
    date = models.DateField()
    driver = models.ForeignKey(
        'employees.Employee', on_delete=models.SET_NULL, null=True, related_name='driver_groups'
    )
    departure_time = models.TimeField()
    meeting_point_name = models.CharField(max_length=200)
    meeting_point_latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    meeting_point_longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    max_members = models.PositiveSmallIntegerField(default=4)
    current_members = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.FORMING)
    estimated_route_km = models.FloatField(default=0.0)
    co2_saved_kg = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'carpool_groups'
        ordering = ['date', 'departure_time']
        indexes = [
            models.Index(fields=['date', 'geo_cluster']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f'Carpool @ {self.geo_cluster} on {self.date} ({self.current_members}/{self.max_members})'


class CarpoolMember(models.Model):
    """Individual member of a carpool group"""
    class Role(models.TextChoices):
        DRIVER = 'driver', 'Driver'
        PASSENGER = 'passenger', 'Passenger'

    group = models.ForeignKey(CarpoolGroup, on_delete=models.CASCADE, related_name='members')
    employee = models.ForeignKey(
        'employees.Employee', on_delete=models.CASCADE, related_name='carpool_memberships'
    )
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.PASSENGER)
    pickup_latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    pickup_longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    pickup_address = models.CharField(max_length=255, blank=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    confirmed = models.BooleanField(default=False)

    class Meta:
        db_table = 'carpool_members'
        unique_together = ['group', 'employee']

    def __str__(self):
        return f'{self.employee} - {self.role} in {self.group}'
