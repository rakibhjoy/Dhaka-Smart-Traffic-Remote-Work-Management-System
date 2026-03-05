from django.contrib import admin
from django.utils.html import format_html
from .models import WorkSchedule, StaggeredRule, ScheduleGenerationLog


@admin.register(WorkSchedule)
class WorkScheduleAdmin(admin.ModelAdmin):
    list_display = ('employee', 'date', 'work_mode_badge', 'suggested_departure', 'is_auto_generated', 'is_confirmed')
    list_filter = ('work_mode', 'is_auto_generated', 'is_confirmed', 'date')
    search_fields = ('employee__user__email', 'employee__user__full_name')
    date_hierarchy = 'date'
    raw_id_fields = ('employee',)
    readonly_fields = ('created_at', 'updated_at')

    @admin.display(description='Work Mode')
    def work_mode_badge(self, obj):
        colors = {'office': '#2563eb', 'remote': '#16a34a', 'leave': '#dc2626'}
        color = colors.get(obj.work_mode, '#6b7280')
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;border-radius:9999px;font-size:11px">{}</span>',
            color, obj.get_work_mode_display()
        )


@admin.register(StaggeredRule)
class StaggeredRuleAdmin(admin.ModelAdmin):
    list_display = ('organization', 'department', 'shift_start', 'shift_end', 'max_employees', 'is_active')
    list_filter = ('organization', 'is_active')
    search_fields = ('organization__name', 'department__name')


@admin.register(ScheduleGenerationLog)
class ScheduleGenerationLogAdmin(admin.ModelAdmin):
    list_display = ('organization', 'date_range_start', 'date_range_end', 'total_schedules_created', 'office_count', 'remote_count', 'generated_at')
    list_filter = ('organization',)
    readonly_fields = ('generated_at',)

    def has_add_permission(self, request):
        return False
