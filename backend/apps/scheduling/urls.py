"""Scheduling URLs"""
from django.urls import path
from .views import (
    MyScheduleView, GenerateScheduleView, OrgScheduleView,
    StaggeredRuleView, ImpactSimulationView, ScheduleGenerationLogView
)

urlpatterns = [
    path('my/', MyScheduleView.as_view(), name='my-schedule'),
    path('generate/', GenerateScheduleView.as_view(), name='generate-schedule'),
    path('org/', OrgScheduleView.as_view(), name='org-schedule'),
    path('stagger-rules/', StaggeredRuleView.as_view(), name='stagger-rules'),
    path('impact/', ImpactSimulationView.as_view(), name='impact-simulation'),
    path('logs/', ScheduleGenerationLogView.as_view(), name='schedule-logs'),
]
