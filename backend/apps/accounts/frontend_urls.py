"""
Frontend URL routes (serve HTML templates)
"""
from django.urls import path
from django.views.generic import TemplateView


urlpatterns = [
    path('', TemplateView.as_view(template_name='index.html'), name='home'),
    path('login/', TemplateView.as_view(template_name='auth/login.html'), name='login'),
    path('dashboard/', TemplateView.as_view(template_name='dashboard/employee.html'), name='employee-dashboard'),
    path('dashboard/hr/', TemplateView.as_view(template_name='dashboard/hr.html'), name='hr-dashboard'),
    path('dashboard/government/', TemplateView.as_view(template_name='dashboard/government.html'), name='gov-dashboard'),
    path('dashboard/admin/', TemplateView.as_view(template_name='dashboard/admin.html'), name='admin-dashboard'),
]
