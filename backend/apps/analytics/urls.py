from django.urls import path
from .views import DashboardSummaryView, CongestionAnalyticsView, ExportScheduleCSVView, ExportSchedulePDFView

urlpatterns = [
    path('dashboard/', DashboardSummaryView.as_view(), name='analytics-dashboard'),
    path('congestion/', CongestionAnalyticsView.as_view(), name='analytics-congestion'),
    path('export/csv/', ExportScheduleCSVView.as_view(), name='export-csv'),
    path('export/pdf/', ExportSchedulePDFView.as_view(), name='export-pdf'),
]
