"""
Audit log middleware - tracks all authenticated requests
"""

from .models import AuditLog
import logging

logger = logging.getLogger(__name__)


class AuditLogMiddleware:
    TRACKED_METHODS = {'POST', 'PUT', 'PATCH', 'DELETE'}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if (
            request.user.is_authenticated
            and request.method in self.TRACKED_METHODS
            and '/api/' in request.path
        ):
            try:
                AuditLog.objects.create(
                    user=request.user,
                    action=self._get_action(request.method),
                    resource=request.path,
                    ip_address=self._get_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                    description=f'{request.method} {request.path}'
                )
            except Exception as e:
                logger.warning(f'Audit log failed: {e}')

        return response

    def _get_action(self, method):
        mapping = {
            'POST': AuditLog.Action.CREATE,
            'PUT': AuditLog.Action.UPDATE,
            'PATCH': AuditLog.Action.UPDATE,
            'DELETE': AuditLog.Action.DELETE,
        }
        return mapping.get(method, AuditLog.Action.VIEW)

    def _get_ip(self, request):
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded:
            return x_forwarded.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')
