from django.contrib.auth.mixins import AccessMixin
from django.shortcuts import redirect
from .models import Club
from django.db.models import Q

class ClubLeaderAndLoginRequiredMixin(AccessMixin):
    """Verify that the current user is authenticated and is a Club Leader."""
 
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        
        # Only allow designated club leaders
        if not request.user.is_club_leader:
            return redirect("login")
        
        return super().dispatch(request, *args, **kwargs)

class ClubManagerAndLoginRequiredMixin(AccessMixin):
    """Verify that the current user is authenticated and can manage clubs (club leader for their clubs only)."""
 
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        
        # Allow designated club leaders (but only for their own clubs)
        if request.user.is_club_leader:
            return super().dispatch(request, *args, **kwargs)
        
        # Allow users who own/created clubs (but only for their own clubs)
        user_has_clubs = Club.objects.filter(
            Q(created_by=request.user) | 
            (Q(leader__user=request.user) if hasattr(request.user, 'clubleader') else Q())
        ).exists()
        
        if user_has_clubs:
            return super().dispatch(request, *args, **kwargs)
        
        # If none of the above, redirect to login
        return redirect("login") 