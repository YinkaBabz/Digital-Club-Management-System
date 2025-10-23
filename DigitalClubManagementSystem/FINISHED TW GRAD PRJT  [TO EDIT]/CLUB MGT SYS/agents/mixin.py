from django.contrib.auth.mixins import AccessMixin
from django.shortcuts import redirect
from django.contrib import messages

class OrganizorAndLoginRequiredMixin(AccessMixin):
    """Verify that the current user is authenticated and is Activity Center Staff."""
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_activity_center_staff:
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)

class ActivityCenterStaffRequiredMixin(AccessMixin):
    """Verify that the current user is authenticated and is Activity Center Staff."""
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_activity_center_staff:
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)

class SupremeAdminRequiredMixin(AccessMixin):
    """Verify that the current user is authenticated and is the Supreme Administrator."""
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not (request.user.is_supreme_admin or request.user.is_superuser):
            messages.error(
                request, 
                "Access Denied: This function is restricted to Supreme Administrator only. "
                "Only the Supreme Administrator can approve clubs, events, and membership requests."
            )
            # Redirect Activity Center Staff to their dashboard
            if request.user.is_activity_center_staff:
                return redirect('leads:admin_dashboard')
            else:
                return self.handle_no_permission()
        
        return super().dispatch(request, *args, **kwargs)

class ClubLeaderRequiredMixin(AccessMixin):
    """Verify that the current user is authenticated and is a club leader."""
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_club_leader:
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)
