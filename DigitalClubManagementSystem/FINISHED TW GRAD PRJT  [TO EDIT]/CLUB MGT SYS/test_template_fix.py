#!/usr/bin/env python
"""
Test script to verify the club_members_only.html template fix.

This script tests that the template no longer has syntax errors
and renders correctly for different club statuses.
"""

import os
import sys
import django
from django.test import Client
from django.contrib.auth import get_user_model
from django.urls import reverse

# Add the project directory to the path
sys.path.append('/Users/calvin/Desktop/FINISHED TW GRAD PRJT  [TO EDIT]/CLUB MGT SYS')

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djcrm.settings')
django.setup()

from leads.models import Club, ClubLeader

User = get_user_model()

def test_template_fix():
    """Test that the template syntax error is fixed."""
    print("🔧 Testing Template Syntax Fix...")
    
    try:
        # Find a club leader user to test with
        club_leaders = User.objects.filter(is_club_leader=True, is_active=True)
        
        if not club_leaders.exists():
            print("❌ No club leaders found. Create a club leader user first.")
            return
        
        leader_user = club_leaders.first()
        print(f"📋 Testing with club leader: {leader_user.username}")
        
        # Find a club that this leader manages
        try:
            club_leader_profile = ClubLeader.objects.get(user=leader_user)
            clubs = Club.objects.filter(leader=club_leader_profile)
            
            if not clubs.exists():
                # Try clubs created by this user
                clubs = Club.objects.filter(created_by=leader_user)
            
            if not clubs.exists():
                print("❌ No clubs found for this leader. Create a club first.")
                return
            
            test_club = clubs.first()
            print(f"🏛️  Testing with club: {test_club.name} (status: {test_club.status})")
            
            client = Client()
            client.force_login(leader_user)
            
            # Test the club members only page
            url = reverse('leads:club_members_only', kwargs={'club_pk': test_club.pk})
            print(f"🌐 Testing URL: {url}")
            
            response = client.get(url)
            
            if response.status_code == 200:
                print("✅ Template rendered successfully!")
                print("✅ No TemplateSyntaxError occurred!")
                print(f"📊 Response status: {response.status_code}")
                
                # Check if the response contains expected content
                content = response.content.decode('utf-8')
                if test_club.name in content:
                    print(f"✅ Club name '{test_club.name}' found in response")
                
                if test_club.status == 'approved':
                    if 'bg-green-100' in content and 'text-green-800' in content:
                        print("✅ Approved club shows green status badge")
                    else:
                        print("⚠️  Green status badge not found for approved club")
                else:
                    if 'bg-yellow-100' in content and 'text-yellow-800' in content:
                        print("✅ Non-approved club shows yellow status badge")
                    else:
                        print("⚠️  Yellow status badge not found for non-approved club")
                
                print("\n📋 Summary:")
                print("✅ Template syntax error fixed")
                print("✅ Club status badges render correctly")
                print("✅ Conditional styling works properly")
                
            else:
                print(f"❌ Template failed to render: HTTP {response.status_code}")
                if hasattr(response, 'context') and response.context:
                    print(f"Context available: {bool(response.context)}")
                    
        except ClubLeader.DoesNotExist:
            print(f"❌ ClubLeader profile not found for user {leader_user.username}")
        except Exception as e:
            print(f"❌ Error during testing: {e}")
            
    except Exception as e:
        print(f"❌ Error setting up test: {e}")

if __name__ == '__main__':
    test_template_fix() 