"""Scheduling serializers"""
from rest_framework import serializers
from .models import WorkSchedule, StaggeredRule, ScheduleGenerationLog


class WorkScheduleSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.user.full_name', read_only=True)
    department = serializers.CharField(source='employee.department.name', read_only=True)
    cluster = serializers.CharField(source='employee.geo_cluster.area_name', read_only=True)

    class Meta:
        model = WorkSchedule
        fields = '__all__'


class StaggeredRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaggeredRule
        fields = '__all__'


class ScheduleGenerationLogSerializer(serializers.ModelSerializer):
    org_name = serializers.CharField(source='organization.name', read_only=True)
    generated_by_name = serializers.CharField(source='generated_by.full_name', read_only=True)

    class Meta:
        model = ScheduleGenerationLog
        fields = '__all__'
