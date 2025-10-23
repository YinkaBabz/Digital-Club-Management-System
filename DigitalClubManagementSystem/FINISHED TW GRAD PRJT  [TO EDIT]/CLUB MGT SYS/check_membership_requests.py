#!/usr/bin/env python
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djcrm.settings')
django.setup()

from leads.models import MembershipRequest, User, Club, UserProfile

def main():
    print("=== MEMBERSHIP REQUEST DIAGNOSTIC REPORT ===")
    print()
    
    # Check total membership requests
    total_requests = MembershipRequest.objects.count()
    print(f"📋 Total membership requests in database: {total_requests}")
    
    if total_requests == 0:
        print("❌ No membership requests found!")
        print("This explains why nothing appears in the approval queue.")
        return
    
    print()
    print("=== ALL MEMBERSHIP REQUESTS ===")
    for request in MembershipRequest.objects.all().select_related('user', 'club', 'club__organization'):
        print(f"📝 Request ID: {request.id}")
        print(f"   Student: {request.user.username} ({request.user.get_full_name()})")
        print(f"   Club: {request.club.name}")
        print(f"   Status: {request.status}")
        print(f"   Club Organization: {request.club.organization}")
        print(f"   Request Date: {request.request_date}")
        print(f"   Archived: {getattr(request, 'archived', 'N/A')}")
        print()
    
    print("=== SUPREME ADMIN ANALYSIS ===")
    # Find supreme admins
    supreme_admins = User.objects.filter(is_supreme_admin=True)
    print(f"👑 Supreme Admins found: {supreme_admins.count()}")
    
    if supreme_admins.count() == 0:
        print("❌ No Supreme Admins found!")
        return
    
    for admin in supreme_admins:
        print(f"   Admin: {admin.username} ({admin.get_full_name()})")
        try:
            admin_profile = admin.userprofile
            print(f"   Organization: {admin_profile}")
            print(f"   Profile ID: {admin_profile.id}")
            
            # Check what requests this admin should see
            admin_requests = MembershipRequest.objects.filter(
                club__organization=admin_profile,
                status__in=['pending', 'in_progress']
            )
            print(f"   Visible Requests: {admin_requests.count()}")
            
            for req in admin_requests:
                print(f"      - {req.user.username} → {req.club.name} ({req.status})")
            
        except Exception as e:
            print(f"   ❌ Error accessing profile: {e}")
        print()
    
    print("=== ORGANIZATION MAPPING ===")
    # Check organization relationships
    organizations = UserProfile.objects.all()
    print(f"🏢 Total Organizations: {organizations.count()}")
    
    for org in organizations:
        print(f"   Org ID: {org.id} - User: {org.user.username}")
        clubs_in_org = Club.objects.filter(organization=org)
        print(f"   Clubs in organization: {clubs_in_org.count()}")
        for club in clubs_in_org:
            print(f"      - {club.name}")
            requests_for_club = MembershipRequest.objects.filter(club=club)
            print(f"        Requests: {requests_for_club.count()}")
        print()
    
    print("=== FILTERING ISSUE ANALYSIS ===")
    # Check the exact filter used in MembershipRequestListView
    print("Testing MembershipRequestListView filter logic...")
    
    for admin in supreme_admins:
        try:
            admin_profile = admin.userprofile
            test_filter = MembershipRequest.objects.filter(
                club__organization=admin_profile,
                status__in=['pending', 'in_progress']
            )
            print(f"Admin {admin.username}: Filter returns {test_filter.count()} requests")
            
            # Alternative filter without organization restriction
            all_pending = MembershipRequest.objects.filter(
                status__in=['pending', 'in_progress']
            )
            print(f"All pending requests (no org filter): {all_pending.count()}")
            
        except Exception as e:
            print(f"Error testing filter for {admin.username}: {e}")

if __name__ == "__main__":
    main() 