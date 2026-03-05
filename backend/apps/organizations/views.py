"""Organizations serializers and views"""
from rest_framework import serializers, generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.urls import path

from .models import Organization, Department
from apps.accounts.permissions import IsOrgAdmin, IsSuperAdmin
from ai_engine import GeoClusteringEngine


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = '__all__'


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = '__all__'


class OrganizationListView(generics.ListCreateAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [IsSuperAdmin]
    queryset = Organization.objects.filter(is_active=True).order_by('name')


class OrganizationDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [IsOrgAdmin]
    queryset = Organization.objects.all()


class DepartmentListView(generics.ListCreateAPIView):
    serializer_class = DepartmentSerializer
    permission_classes = [IsOrgAdmin]

    def get_queryset(self):
        org_id = self.request.query_params.get('org_id')
        if org_id:
            return Department.objects.filter(organization_id=org_id)
        return Department.objects.all()


class TriggerClusteringView(APIView):
    """Trigger K-Means geo-clustering for an organization"""
    permission_classes = [IsOrgAdmin]

    def post(self, request, org_id):
        engine = GeoClusteringEngine()
        result = engine.run(organization_id=int(org_id))
        return Response(result)


urlpatterns = [
    path('', OrganizationListView.as_view(), name='org-list'),
    path('<int:pk>/', OrganizationDetailView.as_view(), name='org-detail'),
    path('departments/', DepartmentListView.as_view(), name='dept-list'),
    path('<int:org_id>/cluster/', TriggerClusteringView.as_view(), name='trigger-clustering'),
]
