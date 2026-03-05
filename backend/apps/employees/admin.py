from django.contrib import admin
from .models import GeoCluster, Employee


@admin.register(GeoCluster)
class GeoClusterAdmin(admin.ModelAdmin):
    list_display = ('name', 'area_name', 'center_latitude', 'center_longitude', 'density_score', 'traffic_weight', 'employee_count')
    list_filter = ('area_name',)
    search_fields = ('name', 'area_name')
    readonly_fields = ('created_at', 'updated_at')

    @admin.display(description='# Employees')
    def employee_count(self, obj):
        return obj.employee_set.count()


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('user', 'organization', 'department', 'preferred_work_mode', 'primary_transport', 'geo_cluster', 'is_carpool_eligible')
    list_filter = ('preferred_work_mode', 'primary_transport', 'is_carpool_eligible', 'organization')
    search_fields = ('user__email', 'user__full_name', 'employee_id')
    raw_id_fields = ('user', 'organization', 'department', 'geo_cluster')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('User', {'fields': ('user', 'employee_id', 'designation')}),
        ('Organization', {'fields': ('organization', 'department', 'geo_cluster')}),
        ('Location', {'fields': ('home_latitude', 'home_longitude', 'home_area')}),
        ('Work Preferences', {'fields': ('preferred_work_mode', 'primary_transport', 'preferred_departure_time', 'avg_commute_time_min')}),
        ('Carpool', {'fields': ('is_carpool_eligible', 'has_own_vehicle', 'vehicle_seats')}),
        ('Meta', {'fields': ('is_active', 'joining_date', 'created_at', 'updated_at')}),
    )
