from django.urls import path
from .views import MyCarpoolView, CarpoolGroupListView, TriggerCarpoolMatchingView

urlpatterns = [
    path('my/', MyCarpoolView.as_view(), name='my-carpool'),
    path('groups/', CarpoolGroupListView.as_view(), name='carpool-groups'),
    path('match/', TriggerCarpoolMatchingView.as_view(), name='carpool-match'),
]
