"""Traffic app URLs"""
from django.urls import path
from .views import (
    LiveCongestionView, CongestionHeatmapView, RouteOptimizationView,
    TriggerPredictionView, TrafficLogListView, DailyStatsView, AreaCongestionHistoryView
)

urlpatterns = [
    path('live/', LiveCongestionView.as_view(), name='traffic-live'),
    path('heatmap/', CongestionHeatmapView.as_view(), name='traffic-heatmap'),
    path('route/', RouteOptimizationView.as_view(), name='traffic-route'),
    path('predict/', TriggerPredictionView.as_view(), name='traffic-predict'),
    path('logs/', TrafficLogListView.as_view(), name='traffic-logs'),
    path('stats/daily/', DailyStatsView.as_view(), name='traffic-daily-stats'),
    path('history/<str:area_name>/', AreaCongestionHistoryView.as_view(), name='area-congestion-history'),
]
