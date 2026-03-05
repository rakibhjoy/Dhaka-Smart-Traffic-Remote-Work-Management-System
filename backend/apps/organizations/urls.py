from django.urls import path
from .views import OrganizationListView, OrganizationDetailView, DepartmentListView, TriggerClusteringView

urlpatterns = [
    path('', OrganizationListView.as_view(), name='org-list'),
    path('<int:pk>/', OrganizationDetailView.as_view(), name='org-detail'),
    path('departments/', DepartmentListView.as_view(), name='dept-list'),
    path('<int:org_id>/cluster/', TriggerClusteringView.as_view(), name='trigger-clustering'),
]
