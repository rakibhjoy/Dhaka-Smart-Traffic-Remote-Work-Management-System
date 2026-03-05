"""Employees serializers and views"""
from rest_framework import serializers, generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.urls import path

from .models import Employee, GeoCluster
from apps.accounts.permissions import IsOrgAdmin


class GeoClusterSerializer(serializers.ModelSerializer):
    class Meta:
        model = GeoCluster
        fields = '__all__'


class EmployeeSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.full_name', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    cluster_name = serializers.CharField(source='geo_cluster.area_name', read_only=True)

    class Meta:
        model = Employee
        fields = '__all__'


class EmployeeListView(generics.ListAPIView):
    serializer_class = EmployeeSerializer
    permission_classes = [IsOrgAdmin]

    def get_queryset(self):
        org_id = self.request.query_params.get('org_id')
        qs = Employee.objects.filter(is_active=True).select_related(
            'user', 'department', 'geo_cluster', 'organization'
        )
        if org_id:
            qs = qs.filter(organization_id=org_id)
        return qs.order_by('user__full_name')


class MyEmployeeProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            emp = Employee.objects.select_related(
                'organization', 'department', 'geo_cluster'
            ).get(user=request.user)
            serializer = EmployeeSerializer(emp)
            return Response(serializer.data)
        except Employee.DoesNotExist:
            return Response({'error': 'Employee profile not found'}, status=status.HTTP_404_NOT_FOUND)

    def patch(self, request):
        try:
            emp = Employee.objects.get(user=request.user)
            # Allow employees to update their location and preferences
            allowed_fields = [
                'home_latitude', 'home_longitude', 'home_area',
                'preferred_work_mode', 'primary_transport',
                'preferred_departure_time', 'is_carpool_eligible'
            ]
            for field in allowed_fields:
                if field in request.data:
                    setattr(emp, field, request.data[field])
            emp.save()
            return Response(EmployeeSerializer(emp).data)
        except Employee.DoesNotExist:
            return Response({'error': 'Employee profile not found'}, status=status.HTTP_404_NOT_FOUND)


class GeoClusterListView(generics.ListAPIView):
    serializer_class = GeoClusterSerializer
    permission_classes = [IsAuthenticated]
    queryset = GeoCluster.objects.all().order_by('-density_score')


urlpatterns = [
    path('', EmployeeListView.as_view(), name='employee-list'),
    path('me/', MyEmployeeProfileView.as_view(), name='my-employee-profile'),
    path('clusters/', GeoClusterListView.as_view(), name='geo-clusters'),
]
