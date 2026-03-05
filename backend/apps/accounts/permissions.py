"""
Custom permissions for role-based access control
"""

from rest_framework.permissions import BasePermission
from .models import User


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.SUPER_ADMIN


class IsOrgAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in (
            User.Role.SUPER_ADMIN, User.Role.ORG_ADMIN
        )


class IsEmployee(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.EMPLOYEE


class IsGovernment(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in (
            User.Role.SUPER_ADMIN, User.Role.GOVERNMENT
        )


class IsOwnOrganization(BasePermission):
    """Ensures org admins can only access their own organization's data."""
    def has_object_permission(self, request, view, obj):
        if request.user.role == User.Role.SUPER_ADMIN:
            return True
        if request.user.role == User.Role.ORG_ADMIN:
            # obj could be Organization, Employee, etc.
            org_id = getattr(obj, 'organization_id', None) or getattr(obj, 'id', None)
            try:
                return request.user.administered_orgs.filter(id=org_id).exists()
            except Exception:
                return False
        return False
