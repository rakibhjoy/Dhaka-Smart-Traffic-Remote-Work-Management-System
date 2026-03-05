"""
Traffic app: API views for congestion data, predictions, and route optimization
"""

from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from django.core.cache import cache

from .models import TrafficLog, CongestionPrediction, DailyTrafficStats, RouteNode, RouteEdge
from .serializers import (
    TrafficLogSerializer, CongestionPredictionSerializer,
    DailyTrafficStatsSerializer, RouteRequestSerializer
)
from apps.accounts.permissions import IsGovernment
from ai_engine import CongestionPredictor, RouteOptimizer


class LiveCongestionView(APIView):
    """Real-time congestion data for all tracked areas"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cache_key = 'live_congestion_data'
        data = cache.get(cache_key)
        if not data:
            predictions = CongestionPrediction.objects.filter(
                prediction_for__gte=timezone.now(),
                prediction_for__lte=timezone.now() + timezone.timedelta(hours=1),
            ).order_by('area_name', '-predicted_at').distinct('area_name')
            serializer = CongestionPredictionSerializer(predictions, many=True)
            data = serializer.data
            cache.set(cache_key, data, 120)  # Cache for 2 minutes
        return Response({'status': 'success', 'data': data, 'updated_at': timezone.now()})


class CongestionHeatmapView(APIView):
    """Aggregated heatmap data for government dashboard"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cache_key = 'congestion_heatmap'
        data = cache.get(cache_key)
        if not data:
            predictions = CongestionPrediction.objects.filter(
                prediction_for__gte=timezone.now(),
            ).order_by('area_name', '-predicted_at').distinct('area_name')
            data = [
                {
                    'area': p.area_name,
                    'lat': float(p.latitude),
                    'lon': float(p.longitude),
                    'level': float(p.predicted_congestion),
                    'severity': p.severity,
                    'confidence': float(p.confidence_score),
                }
                for p in predictions
            ]
            cache.set(cache_key, data, 180)
        return Response({'status': 'success', 'heatmap': data})


class RouteOptimizationView(APIView):
    """Route optimization endpoint"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = RouteRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        cache_key = f'route_{data["origin_lat"]}_{data["origin_lon"]}_{data["dest_lat"]}_{data["dest_lon"]}'
        result = cache.get(cache_key)
        if not result:
            optimizer = RouteOptimizer()
            result = optimizer.find_routes(
                origin_lat=float(data['origin_lat']),
                origin_lon=float(data['origin_lon']),
                dest_lat=float(data['dest_lat']),
                dest_lon=float(data['dest_lon']),
            )
            cache.set(cache_key, result, 300)
        return Response(result)


class TriggerPredictionView(APIView):
    """Manually trigger congestion prediction update"""
    permission_classes = [IsGovernment]

    def post(self, request):
        predictor = CongestionPredictor()
        result = predictor.predict_and_store()
        cache.delete('live_congestion_data')
        cache.delete('congestion_heatmap')
        return Response(result)


class TrafficLogListView(generics.ListCreateAPIView):
    serializer_class = TrafficLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = TrafficLog.objects.all()
        area = self.request.query_params.get('area')
        hours = self.request.query_params.get('hours', 24)
        if area:
            qs = qs.filter(area_name__icontains=area)
        since = timezone.now() - timezone.timedelta(hours=int(hours))
        return qs.filter(recorded_at__gte=since).order_by('-recorded_at')


class DailyStatsView(generics.ListAPIView):
    serializer_class = DailyTrafficStatsSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        days = int(self.request.query_params.get('days', 30))
        since = timezone.now().date() - timezone.timedelta(days=days)
        return DailyTrafficStats.objects.filter(date__gte=since).order_by('-date')


class AreaCongestionHistoryView(APIView):
    """Historical congestion for a specific area"""
    permission_classes = [IsAuthenticated]

    def get(self, request, area_name):
        days = int(request.query_params.get('days', 7))
        since = timezone.now() - timezone.timedelta(days=days)
        logs = TrafficLog.objects.filter(
            area_name=area_name,
            recorded_at__gte=since
        ).order_by('recorded_at').values('recorded_at', 'congestion_level', 'hour_of_day')

        return Response({'area': area_name, 'history': list(logs)})
