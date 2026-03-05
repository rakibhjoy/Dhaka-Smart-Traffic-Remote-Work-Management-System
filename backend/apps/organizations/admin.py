from django.contrib import admin
from .models import Organization, Department


class DepartmentInline(admin.TabularInline):
    model = Department
    extra = 1
    fields = ('name', 'default_work_start', 'default_work_end')


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('name', 'sector', 'area', 'total_employees', 'min_remote_percent', 'max_office_capacity_percent', 'created_at')
    list_filter = ('sector',)
    search_fields = ('name', 'sector', 'area')
    inlines = [DepartmentInline]
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Basic Info', {'fields': ('name', 'sector', 'address', 'area')}),
        ('Location', {'fields': ('latitude', 'longitude')}),
        ('Policy', {'fields': ('min_remote_percent', 'max_office_capacity_percent')}),
        ('Meta', {'fields': ('is_active', 'created_at', 'updated_at')}),
    )


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'organization', 'default_work_start', 'default_work_end')
    list_filter = ('organization',)
    search_fields = ('name', 'organization__name')
