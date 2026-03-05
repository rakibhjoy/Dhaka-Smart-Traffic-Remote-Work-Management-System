"""
Traffic app WebSocket routing
"""
from django.urls import path
from .consumers import CongestionConsumer

websocket_urlpatterns = [
    path('ws/congestion/', CongestionConsumer.as_asgi()),
]
