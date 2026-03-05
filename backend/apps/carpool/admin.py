from django.contrib import admin
from django.utils.html import format_html
from .models import CarpoolGroup, CarpoolMember


class CarpoolMemberInline(admin.TabularInline):
    model = CarpoolMember
    extra = 0
    fields = ('employee', 'role', 'pickup_latitude', 'pickup_longitude', 'joined_at')
    readonly_fields = ('joined_at',)
    raw_id_fields = ('employee',)


@admin.register(CarpoolGroup)
class CarpoolGroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'geo_cluster', 'date', 'departure_time', 'status_badge', 'member_count')
    list_filter = ('status', 'geo_cluster', 'date')
    search_fields = ('geo_cluster__name',)
    readonly_fields = ('created_at', 'updated_at')
    inlines = [CarpoolMemberInline]
    date_hierarchy = 'date'

    @admin.display(description='Status')
    def status_badge(self, obj):
        colors = {'forming': '#f59e0b', 'confirmed': '#2563eb', 'active': '#16a34a', 'completed': '#6b7280', 'cancelled': '#dc2626'}
        color = colors.get(obj.status, '#6b7280')
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;border-radius:9999px;font-size:11px">{}</span>',
            color, obj.get_status_display()
        )

    @admin.display(description='Members')
    def member_count(self, obj):
        return obj.members.count()


@admin.register(CarpoolMember)
class CarpoolMemberAdmin(admin.ModelAdmin):
    list_display = ('employee', 'group', 'role', 'joined_at')
    list_filter = ('role',)
    raw_id_fields = ('employee', 'group')
    readonly_fields = ('joined_at',)
