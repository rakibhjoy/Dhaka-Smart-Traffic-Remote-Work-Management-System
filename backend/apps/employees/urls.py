from django.urls import path
from .views import EmployeeListView, MyEmployeeProfileView, GeoClusterListView

urlpatterns = [
    path('', EmployeeListView.as_view(), name='employee-list'),
    path('me/', MyEmployeeProfileView.as_view(), name='my-employee-profile'),
    path('clusters/', GeoClusterListView.as_view(), name='geo-clusters'),
]
