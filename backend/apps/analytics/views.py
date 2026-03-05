"""Analytics views and serializers"""
from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.urls import path
from django.utils import timezone
from django.db.models import Avg, Max, Count, Sum
from django.http import HttpResponse

from apps.traffic.models import DailyTrafficStats, CongestionPrediction
from apps.scheduling.models import WorkSchedule
from apps.carpool.models import CarpoolGroup
from apps.accounts.permissions import IsGovernment, IsOrgAdmin

try:
    import csv
    import io
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


class DashboardSummaryView(APIView):
    """Summary statistics for HR dashboard"""
    permission_classes = [IsOrgAdmin]

    def get(self, request):
        org_id = request.query_params.get('org_id')
        today = timezone.localdate()
        week_start = today - timezone.timedelta(days=today.weekday())

        schedules_today = WorkSchedule.objects.filter(date=today)
        if org_id:
            schedules_today = schedules_today.filter(employee__organization_id=org_id)

        total = schedules_today.count()
        office = schedules_today.filter(work_mode='office').count()
        remote = schedules_today.filter(work_mode='remote').count()

        # Weekly trend
        weekly = WorkSchedule.objects.filter(
            date__range=[week_start, today]
        )
        if org_id:
            weekly = weekly.filter(employee__organization_id=org_id)
        weekly_data = weekly.values('date', 'work_mode').annotate(count=Count('id'))

        # Carpool stats
        carpool_today = CarpoolGroup.objects.filter(date=today)
        if org_id:
            carpool_today = carpool_today.filter(geo_cluster__employees__organization_id=org_id)

        return Response({
            'today': {
                'total_employees': total,
                'office_count': office,
                'remote_count': remote,
                'remote_percent': round(remote / total * 100, 1) if total else 0,
                'office_percent': round(office / total * 100, 1) if total else 0,
            },
            'carpool': {
                'active_groups': carpool_today.count(),
                'employees_carpooling': carpool_today.aggregate(s=Sum('current_members'))['s'] or 0,
            },
            'weekly_trend': list(weekly_data),
        })


class CongestionAnalyticsView(APIView):
    """Congestion analytics for government dashboard"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        days = int(request.query_params.get('days', 30))
        since = timezone.localdate() - timezone.timedelta(days=days)

        stats = DailyTrafficStats.objects.filter(date__gte=since)
        area_stats = stats.values('area_name').annotate(
            avg_morning=Avg('avg_morning_congestion'),
            avg_evening=Avg('avg_evening_congestion'),
            peak=Max('peak_congestion'),
            total_vehicles_saved=Sum('vehicles_saved'),
            total_co2_saved=Sum('co2_saved_kg'),
        ).order_by('-peak')

        daily_trend = stats.values('date').annotate(
            avg_congestion=Avg('peak_congestion'),
            total_saved=Sum('vehicles_saved'),
        ).order_by('date')

        # Hour-of-day congestion pattern
        from apps.traffic.models import TrafficLog
        hourly = TrafficLog.objects.filter(
            recorded_at__date__gte=since
        ).values('hour_of_day').annotate(
            avg_level=Avg('congestion_level')
        ).order_by('hour_of_day')

        return Response({
            'area_stats': list(area_stats),
            'daily_trend': list(daily_trend),
            'hourly_pattern': list(hourly),
        })


class ExportScheduleCSVView(APIView):
    """Export schedule as CSV"""
    permission_classes = [IsOrgAdmin]

    def get(self, request):
        org_id = request.query_params.get('org_id')
        date_str = request.query_params.get('date', str(timezone.localdate()))
        schedules = WorkSchedule.objects.filter(
            date=date_str
        ).select_related('employee', 'employee__user', 'employee__department')
        if org_id:
            schedules = schedules.filter(employee__organization_id=org_id)

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Employee ID', 'Name', 'Department', 'Date', 'Work Mode',
                         'Departure Time', 'Work Start', 'Work End', 'Confirmed'])
        for s in schedules:
            writer.writerow([
                s.employee.employee_id,
                s.employee.user.full_name,
                s.employee.department.name if s.employee.department else '',
                s.date,
                s.work_mode,
                s.suggested_departure or '',
                s.work_start_time or '',
                s.work_end_time or '',
                s.is_confirmed,
            ])

        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="schedule_{date_str}.csv"'
        return response


class ExportSchedulePDFView(APIView):
    """Export schedule as PDF"""
    permission_classes = [IsOrgAdmin]

    def get(self, request):
        if not REPORTLAB_AVAILABLE:
            return Response({'error': 'PDF export not available'}, status=503)

        org_id = request.query_params.get('org_id')
        date_str = request.query_params.get('date', str(timezone.localdate()))

        schedules = WorkSchedule.objects.filter(date=date_str).select_related(
            'employee', 'employee__user', 'employee__department'
        )
        if org_id:
            schedules = schedules.filter(employee__organization_id=org_id)

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(f'Work Schedule - {date_str}', styles['Title']),
            Spacer(1, 12),
        ]

        data = [['Name', 'Department', 'Mode', 'Departure', 'Start', 'End']]
        for s in schedules:
            data.append([
                s.employee.user.full_name,
                s.employee.department.name if s.employee.department else '-',
                s.work_mode.upper(),
                str(s.suggested_departure or '-'),
                str(s.work_start_time or '-'),
                str(s.work_end_time or '-'),
            ])

        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4ff')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(table)
        doc.build(elements)

        buffer.seek(0)
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="schedule_{date_str}.pdf"'
        return response


urlpatterns = [
    path('dashboard/', DashboardSummaryView.as_view(), name='analytics-dashboard'),
    path('congestion/', CongestionAnalyticsView.as_view(), name='analytics-congestion'),
    path('export/csv/', ExportScheduleCSVView.as_view(), name='export-csv'),
    path('export/pdf/', ExportSchedulePDFView.as_view(), name='export-pdf'),
]
