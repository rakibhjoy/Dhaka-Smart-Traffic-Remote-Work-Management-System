"""
Organization and Department models
"""

from django.db import models


class Organization(models.Model):
    class Sector(models.TextChoices):
        BANKING = 'banking', 'Banking & Finance'
        TECH = 'tech', 'Technology'
        HEALTHCARE = 'healthcare', 'Healthcare'
        EDUCATION = 'education', 'Education'
        GOVERNMENT = 'government', 'Government'
        RETAIL = 'retail', 'Retail & Commerce'
        MANUFACTURING = 'manufacturing', 'Manufacturing'
        TELECOM = 'telecom', 'Telecommunication'
        OTHER = 'other', 'Other'

    name = models.CharField(max_length=255)
    sector = models.CharField(max_length=30, choices=Sector.choices, default=Sector.OTHER)
    address = models.TextField()
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    area = models.CharField(max_length=100, blank=True, help_text='Dhaka area/zone (e.g., Gulshan, Motijheel)')
    total_employees = models.PositiveIntegerField(default=0)
    max_office_capacity_percent = models.PositiveSmallIntegerField(
        default=70, help_text='Maximum % of employees allowed in office simultaneously'
    )
    min_remote_percent = models.PositiveSmallIntegerField(
        default=25, help_text='Minimum % of employees required to work remotely'
    )
    logo = models.ImageField(upload_to='org_logos/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    admin = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, related_name='administered_orgs'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'organizations'
        ordering = ['name']
        indexes = [
            models.Index(fields=['sector']),
            models.Index(fields=['area']),
        ]

    def __str__(self):
        return self.name

    @property
    def office_capacity_count(self):
        return int(self.total_employees * self.max_office_capacity_percent / 100)


class Department(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='departments')
    name = models.CharField(max_length=100)
    head = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='headed_departments'
    )
    floor_number = models.SmallIntegerField(default=1)
    default_work_start = models.TimeField(default='09:00')
    default_work_end = models.TimeField(default='18:00')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'departments'
        unique_together = ['organization', 'name']

    def __str__(self):
        return f'{self.organization.name} - {self.name}'
