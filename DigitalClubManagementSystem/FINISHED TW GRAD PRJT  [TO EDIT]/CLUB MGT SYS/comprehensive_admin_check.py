#!/usr/bin/env python
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djcrm.settings')
django.setup()

from leads.models import User, MembershipRequest, UserProfile

def main():
    print("=== COMPREHENSIVE ADMIN & USER ANALYSIS ===")
    print()
    
    # Find user Joel
    print("🔍 SEARCHING FOR JOEL...")
    joel_users = User.objects.filter(username__icontains='joel')
    if joel_users.exists():
        for joel in joel_users:
            print(f"✅ Found: {joel.username} ({joel.get_full_name()})")
            print(f"   Email: {joel.email}")
            print(f"   is_superuser: {joel.is_superuser}")
            print(f"   is_staff: {joel.is_staff}")
            print(f"   is_activity_center_staff: {joel.is_activity_center_staff}")
            print(f"   is_supreme_admin: {joel.is_supreme_admin}")
            print(f"   is_club_leader: {joel.is_club_leader}")
            print(f"   is_active: {joel.is_active}")
            
            # Check if Joel has a userprofile
            try:
                joel_profile = joel.userprofile
                print(f"   UserProfile: {joel_profile} (ID: {joel_profile.id})")
            except:
                print(f"   ❌ No UserProfile found - THIS IS THE ISSUE!")
            print()
    else:
        print("❌ No user with 'joel' in username found")
        print("Let's check all users...")
        
    print("=== ALL USERS ANALYSIS ===")
    all_users = User.objects.all()
    print(f"Total users: {all_users.count()}")
    
    for user in all_users:
        admin_types = []
        if user.is_superuser:
            admin_types.append("SUPERUSER")
        if user.is_staff:
            admin_types.append("STAFF")
        if user.is_activity_center_staff:
            admin_types.append("ACTIVITY_CENTER_STAFF")
        if user.is_supreme_admin:
            admin_types.append("SUPREME_ADMIN")
        if user.is_club_leader:
            admin_types.append("CLUB_LEADER")
            
        admin_status = " | ".join(admin_types) if admin_types else "REGULAR_USER"
        
        print(f"👤 {user.username} ({user.get_full_name()}) - {admin_status}")
        
        # Check UserProfile
        try:
            profile = user.userprofile
            print(f"   Profile: ✅ (ID: {profile.id})")
        except:
            print(f"   Profile: ❌ MISSING")
        print()
    
    print("=== SUPREME ADMIN REQUIREMENTS CHECK ===")
    print("Checking what makes a Supreme Admin...")
    
    # Check different ways to identify Supreme Admins
    supreme_admin_candidates = []
    
    # Method 1: is_supreme_admin flag
    method1 = User.objects.filter(is_supreme_admin=True)
    print(f"Method 1 (is_supreme_admin=True): {method1.count()} users")
    for user in method1:
        supreme_admin_candidates.append(user)
        print(f"   - {user.username}")
    
    # Method 2: is_superuser flag
    method2 = User.objects.filter(is_superuser=True)
    print(f"Method 2 (is_superuser=True): {method2.count()} users")
    for user in method2:
        if user not in supreme_admin_candidates:
            supreme_admin_candidates.append(user)
        print(f"   - {user.username}")
    
    # Method 3: is_activity_center_staff + specific conditions
    method3 = User.objects.filter(is_activity_center_staff=True)
    print(f"Method 3 (is_activity_center_staff=True): {method3.count()} users")
    for user in method3:
        if user not in supreme_admin_candidates:
            supreme_admin_candidates.append(user)
        print(f"   - {user.username}")
    
    print()
    print("=== MEMBERSHIP REQUEST VISIBILITY TEST ===")
    print("Testing which admins can see membership requests...")
    
    for admin in supreme_admin_candidates:
        print(f"\n🧪 Testing admin: {admin.username}")
        try:
            admin_profile = admin.userprofile
            print(f"   Profile: ✅ {admin_profile}")
            
            # Test current filter logic
            visible_requests = MembershipRequest.objects.filter(
                club__organization=admin_profile,
                status__in=['pending', 'in_progress']
            )
            print(f"   Current Filter Result: {visible_requests.count()} requests")
            
            # Test alternative: all pending requests
            all_pending = MembershipRequest.objects.filter(
                status__in=['pending', 'in_progress']
            )
            print(f"   All Pending Requests: {all_pending.count()} requests")
            
            if visible_requests.count() < all_pending.count():
                print(f"   ⚠️  ISSUE: Admin can only see {visible_requests.count()} of {all_pending.count()} requests")
                print(f"   🔧 SOLUTION: Need to fix organization filtering")
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    print()
    print("=== ORGANIZATION MAPPING ISSUE ===")
    print("Analyzing organization relationships...")
    
    # Check all organizations
    orgs = UserProfile.objects.all()
    print(f"Total UserProfiles/Organizations: {orgs.count()}")
    
    for org in orgs:
        print(f"📁 Org: {org.user.username} (ID: {org.id})")
        clubs = org.club_set.all()  # Related clubs
        print(f"   Clubs: {clubs.count()}")
        for club in clubs:
            print(f"     - {club.name}")
            requests = MembershipRequest.objects.filter(club=club)
            print(f"       Requests: {requests.count()}")

if __name__ == "__main__":
    main() 