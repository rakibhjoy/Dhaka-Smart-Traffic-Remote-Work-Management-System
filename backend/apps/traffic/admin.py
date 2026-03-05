from django.contrib import admin
from django.utils.html import format_html
from .models import TrafficLog, CongestionPrediction, RouteNode, RouteEdge, DailyTrafficStats


@admin.register(TrafficLog)
class TrafficLogAdmin(admin.ModelAdmin):
    list_display = ('area_name', 'congestion_level_bar', 'speed_kmh', 'vehicle_count', 'is_peak_hour', 'recorded_at')
    list_filter = ('is_peak_hour', 'area_name', 'hour_of_day')
    search_fields = ('area_name',)
    readonly_fields = ('recorded_at',)
    date_hierarchy = 'recorded_at'

    @admin.display(description='Congestion')
    def congestion_level_bar(self, obj):
        pct = int(obj.congestion_level * 100)
        color = '#dc2626' if pct > 75 else '#f59e0b' if pct > 50 else '#16a34a'
        return format_html(
            '<div style="width:100px;background:#e5e7eb;border-radius:4px;overflow:hidden">'
            '<div style="width:{pct}%;background:{color};height:12px"></div></div>&nbsp;{pct}%',
            pct=pct, color=color
        )


@admin.register(CongestionPrediction)
class CongestionPredictionAdmin(admin.ModelAdmin):
    list_display = ('area_name', 'prediction_for', 'predicted_congestion', 'severity', 'confidence_score', 'is_alert_sent', 'predicted_at')
    list_filter = ('severity', 'is_alert_sent', 'area_name')
    search_fields = ('area_name',)
    readonly_fields = ('predicted_at',)


class RouteEdgeInline(admin.TabularInline):
    model = RouteEdge
    fk_name = 'from_node'
    extra = 0
    fields = ('to_node', 'distance_km', 'base_time_min', 'current_congestion')


@admin.register(RouteNode)
class RouteNodeAdmin(admin.ModelAdmin):
    list_display = ('name', 'area', 'latitude', 'longitude', 'node_type')
    list_filter = ('node_type', 'area')
    search_fields = ('name', 'area')
    inlines = [RouteEdgeInline]


@admin.register(RouteEdge)
class RouteEdgeAdmin(admin.ModelAdmin):
    list_display = ('from_node', 'to_node', 'distance_km', 'base_time_min', 'current_congestion', 'updated_at')
    list_filter = ('from_node__area',)
    search_fields = ('from_node__name', 'to_node__name')
    readonly_fields = ('updated_at',)


@admin.register(DailyTrafficStats)
class DailyTrafficStatsAdmin(admin.ModelAdmin):
    list_display = ('date', 'area_name', 'peak_congestion', 'avg_morning_congestion', 'total_vehicles_estimated', 'vehicles_saved')
    list_filter = ('area_name',)
    date_hierarchy = 'date'
