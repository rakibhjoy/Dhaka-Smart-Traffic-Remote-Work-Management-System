"""
Scheduling app: API views for work schedule management
"""

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone

from .models import WorkSchedule, StaggeredRule, ScheduleGenerationLog
from .serializers import WorkScheduleSerializer, StaggeredRuleSerializer, ScheduleGenerationLogSerializer
from apps.accounts.permissions import IsOrgAdmin
from ai_engine import SmartScheduleGenerator, ImpactSimulator


class MyScheduleView(APIView):
    """Employee's own schedule"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        days = int(request.query_params.get('days', 14))
        since = timezone.localdate()
        until = since + timezone.timedelta(days=days)
        schedules = WorkSchedule.objects.filter(
            employee__user=request.user,
            date__range=[since, until]
        ).select_related('employee').order_by('date')
        serializer = WorkScheduleSerializer(schedules, many=True)
        return Response(serializer.data)

    def patch(self, request):
        """Employee confirms or provides override for their schedule"""
        date_str = request.data.get('date')
        override = request.data.get('override_reason', '')
        try:
            schedule = WorkSchedule.objects.get(
                employee__user=request.user,
                date=date_str
            )
            if override:
                schedule.override_reason = override
            schedule.is_confirmed = True
            schedule.save()
            return Response(WorkScheduleSerializer(schedule).data)
        except WorkSchedule.DoesNotExist:
            return Response({'error': 'Schedule not found'}, status=status.HTTP_404_NOT_FOUND)


class GenerateScheduleView(APIView):
    """HR/Admin: Generate smart schedules for organization"""
    permission_classes = [IsOrgAdmin]

    def post(self, request):
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        org_id = request.data.get('organization_id')

        if not all([start_date, end_date, org_id]):
            return Response(
                {'error': 'start_date, end_date, and organization_id are required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        from datetime import date
        generator = SmartScheduleGenerator(
            organization_id=int(org_id),
            user_id=request.user.id
        )
        result = generator.generate(
            date.fromisoformat(start_date),
            date.fromisoformat(end_date)
        )
        return Response(result)


class OrgScheduleView(generics.ListAPIView):
    """HR: View all employees' schedules for an organization"""
    serializer_class = WorkScheduleSerializer
    permission_classes = [IsOrgAdmin]

    def get_queryset(self):
        org_id = self.request.query_params.get('org_id')
        date_str = self.request.query_params.get('date', str(timezone.localdate()))
        qs = WorkSchedule.objects.filter(date=date_str).select_related(
            'employee', 'employee__user', 'employee__department', 'employee__geo_cluster'
        )
        if org_id:
            qs = qs.filter(employee__organization_id=org_id)
        elif not self.request.user.role == 'super_admin':
            qs = qs.filter(
                employee__organization__admin=self.request.user
            )
        return qs.order_by('suggested_departure', 'employee__user__full_name')


class StaggeredRuleView(generics.ListCreateAPIView):
    serializer_class = StaggeredRuleSerializer
    permission_classes = [IsOrgAdmin]

    def get_queryset(self):
        org_id = self.request.query_params.get('org_id')
        qs = StaggeredRule.objects.filter(is_active=True)
        if org_id:
            qs = qs.filter(organization_id=org_id)
        return qs


class ImpactSimulationView(APIView):
    """Simulate impact of current scheduling policy"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org_id = request.query_params.get('org_id')
        date_str = request.query_params.get('date')
        simulator = ImpactSimulator()
        if org_id:
            result = simulator.simulate(int(org_id), date_str)
        else:
            result = simulator.simulate_city_wide()
        return Response(result)


class ScheduleGenerationLogView(generics.ListAPIView):
    serializer_class = ScheduleGenerationLogSerializer
    permission_classes = [IsOrgAdmin]

    def get_queryset(self):
        org_id = self.request.query_params.get('org_id')
        qs = ScheduleGenerationLog.objects.select_related('organization', 'generated_by')
        if org_id:
            qs = qs.filter(organization_id=org_id)
        return qs[:20]
