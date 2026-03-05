"""
Work Schedule and Staggered Rules models
"""

from django.db import models


class WorkSchedule(models.Model):
    """Daily work schedule for each employee"""
    class Mode(models.TextChoices):
        OFFICE = 'office', 'Office'
        REMOTE = 'remote', 'Remote'
        LEAVE = 'leave', 'Leave'

    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='schedules')
    date = models.DateField()
    work_mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.OFFICE)
    suggested_departure = models.TimeField(null=True, blank=True)
    actual_departure = models.TimeField(null=True, blank=True)
    work_start_time = models.TimeField(null=True, blank=True)
    work_end_time = models.TimeField(null=True, blank=True)
    is_auto_generated = models.BooleanField(default=True)
    is_confirmed = models.BooleanField(default=False)
    override_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'work_schedules'
        unique_together = ['employee', 'date']
        ordering = ['date', 'suggested_departure']
        indexes = [
            models.Index(fields=['date', 'work_mode']),
            models.Index(fields=['employee', 'date']),
        ]

    def __str__(self):
        return f'{self.employee} - {self.date} - {self.work_mode}'


class StaggeredRule(models.Model):
    """Staggered timing rules for departments"""
    organization = models.ForeignKey(
        'organizations.Organization', on_delete=models.CASCADE, related_name='stagger_rules'
    )
    department = models.ForeignKey(
        'organizations.Department', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='stagger_rules'
    )
    day_of_week = models.SmallIntegerField(
        default=0, help_text='0=Monday ... 4=Friday, -1=All weekdays'
    )
    shift_start = models.TimeField()
    shift_end = models.TimeField()
    max_employees = models.PositiveSmallIntegerField(help_text='Max employees in office during this shift')
    priority = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'staggered_rules'
        ordering = ['day_of_week', 'shift_start']

    def __str__(self):
        dept_name = self.department.name if self.department else 'All Depts'
        return f'{self.organization} - {dept_name} - {self.shift_start}'


class ScheduleGenerationLog(models.Model):
    """Log of schedule generation runs"""
    organization = models.ForeignKey(
        'organizations.Organization', on_delete=models.CASCADE, related_name='schedule_logs'
    )
    generated_by = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, related_name='schedule_generations'
    )
    date_range_start = models.DateField()
    date_range_end = models.DateField()
    total_schedules_created = models.PositiveIntegerField(default=0)
    office_count = models.PositiveIntegerField(default=0)
    remote_count = models.PositiveIntegerField(default=0)
    avg_departure_time = models.TimeField(null=True, blank=True)
    generated_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = 'schedule_generation_logs'
        ordering = ['-generated_at']

    def __str__(self):
        return f'{self.organization} - {self.date_range_start} to {self.date_range_end}'
