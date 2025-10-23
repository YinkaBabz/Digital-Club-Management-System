#!/usr/bin/env python
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djcrm.settings')
django.setup()

from leads.models import Event, User
from datetime import datetime, timedelta
from django.utils import timezone

def test_calendar():
    print("=== CALENDAR FUNCTIONALITY TEST ===")
    print()
    
    # Check existing events
    events = Event.objects.filter(status='approved')
    print(f"📅 Approved Events: {events.count()}")
    
    for event in events:
        print(f"   - {event.title} on {event.date_time.strftime('%Y-%m-%d %H:%M')}")
    
    print()
    print("=== TESTING CALENDAR DATA GENERATION ===")
    
    # Find a test user
    users = User.objects.all()[:3]
    for user in users:
        print(f"\n🧪 Testing calendar for user: {user.username}")
        print(f"   Roles: {'Admin' if user.is_activity_center_staff else 'Club Leader' if user.is_club_leader else 'Student'}")
        
        # Simulate the calendar data generation (simplified)
        from datetime import date
        import calendar
        
        today = date.today()
        month = today.month
        year = today.year
        
        # Get events for current month (simplified logic)
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)
        
        month_events = Event.objects.filter(
            status='approved',
            date_time__gte=start_date,
            date_time__lt=end_date
        )
        
        print(f"   Events this month ({calendar.month_name[month]}): {month_events.count()}")
        for event in month_events:
            print(f"      - {event.title} on day {event.date_time.day}")
    
    print()
    print("✅ Calendar test completed!")
    print("🎯 The calendar should now display:")
    print("   - Monthly grid with event indicators")
    print("   - Event count badges on days with events")
    print("   - Hover tooltips with event details")
    print("   - Navigation between months")
    print("   - User-specific event filtering")

if __name__ == "__main__":
    test_calendar() 