"""
Traffic app serializers
"""
from rest_framework import serializers
from .models import TrafficLog, CongestionPrediction, DailyTrafficStats


class TrafficLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrafficLog
        fields = '__all__'


class CongestionPredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CongestionPrediction
        fields = '__all__'


class DailyTrafficStatsSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyTrafficStats
        fields = '__all__'


class RouteRequestSerializer(serializers.Serializer):
    origin_lat = serializers.FloatField()
    origin_lon = serializers.FloatField()
    dest_lat = serializers.FloatField()
    dest_lon = serializers.FloatField()
