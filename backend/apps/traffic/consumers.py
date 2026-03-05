"""
WebSocket consumer for real-time congestion updates
"""

import json
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from django.core.cache import cache


class CongestionConsumer(AsyncWebsocketConsumer):
    GROUP_NAME = 'congestion_updates'

    async def connect(self):
        await self.channel_layer.group_add(self.GROUP_NAME, self.channel_name)
        await self.accept()
        # Send current state immediately
        await self.send_current_congestion()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.GROUP_NAME, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        if data.get('type') == 'ping':
            await self.send(text_data=json.dumps({'type': 'pong'}))

    async def congestion_update(self, event):
        """Handle congestion update broadcast from Celery task"""
        await self.send(text_data=json.dumps(event['data']))

    async def send_current_congestion(self):
        """Push current congestion snapshot to new connection"""
        from apps.traffic.models import CongestionPrediction
        from django.utils import timezone
        from asgiref.sync import sync_to_async

        @sync_to_async
        def get_predictions():
            return list(
                CongestionPrediction.objects.filter(
                    prediction_for__gte=timezone.now()
                ).order_by('area_name', '-predicted_at').distinct('area_name').values(
                    'area_name', 'predicted_congestion', 'severity', 'latitude', 'longitude'
                )[:50]
            )

        predictions = await get_predictions()
        await self.send(text_data=json.dumps({
            'type': 'congestion_snapshot',
            'data': [
                {
                    'area': p['area_name'],
                    'level': float(p['predicted_congestion']),
                    'severity': p['severity'],
                    'lat': float(p['latitude']),
                    'lon': float(p['longitude']),
                }
                for p in predictions
            ]
        }))
