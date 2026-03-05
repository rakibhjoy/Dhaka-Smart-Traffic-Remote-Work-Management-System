"""Carpool views"""
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import serializers
from django.urls import path
from django.utils import timezone

from .models import CarpoolGroup, CarpoolMember
from apps.accounts.permissions import IsOrgAdmin
from ai_engine import CarpoolMatcher


class CarpoolGroupSerializer(serializers.ModelSerializer):
    cluster_name = serializers.CharField(source='geo_cluster.area_name', read_only=True)
    driver_name = serializers.CharField(source='driver.user.full_name', read_only=True)

    class Meta:
        model = CarpoolGroup
        fields = '__all__'


class CarpoolMemberSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.user.full_name', read_only=True)

    class Meta:
        model = CarpoolMember
        fields = '__all__'


class MyCarpoolView(APIView):
    """Current user's carpool group"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.localdate()
        memberships = CarpoolMember.objects.filter(
            employee__user=request.user,
            group__date__gte=today
        ).select_related('group', 'group__driver', 'group__geo_cluster')[:5]
        return Response([{
            'group_id': m.group.id,
            'date': str(m.group.date),
            'role': m.role,
            'departure_time': str(m.group.departure_time),
            'meeting_point': m.group.meeting_point_name,
            'driver_name': m.group.driver.user.full_name if m.group.driver else None,
            'members_count': m.group.current_members,
            'status': m.group.status,
            'co2_saved': m.group.co2_saved_kg,
        } for m in memberships])


class TriggerCarpoolMatchingView(APIView):
    permission_classes = [IsOrgAdmin]

    def post(self, request):
        org_id = request.data.get('organization_id')
        date_str = request.data.get('date', str(timezone.localdate()))
        from datetime import date
        matcher = CarpoolMatcher()
        result = matcher.match_for_date(int(org_id), date.fromisoformat(date_str))
        return Response(result)


class CarpoolGroupListView(generics.ListAPIView):
    serializer_class = CarpoolGroupSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        date_str = self.request.query_params.get('date', str(timezone.localdate()))
        return CarpoolGroup.objects.filter(date=date_str).select_related(
            'geo_cluster', 'driver', 'driver__user'
        ).order_by('departure_time')


urlpatterns = [
    path('my/', MyCarpoolView.as_view(), name='my-carpool'),
    path('groups/', CarpoolGroupListView.as_view(), name='carpool-groups'),
    path('match/', TriggerCarpoolMatchingView.as_view(), name='carpool-match'),
]
