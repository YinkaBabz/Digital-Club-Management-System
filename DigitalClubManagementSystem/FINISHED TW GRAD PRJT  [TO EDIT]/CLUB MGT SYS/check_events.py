#!/usr/bin/env python
import os
import sys
import django

# Setup Django environment
sys.path.append('/Users/calvin/Desktop/FINISHED TW GRAD PRJT  [TO EDIT]/CLUB MGT SYS')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djcrm.settings')
django.setup()

from leads.models import Event

def main():
    print("=== EVENT DIAGNOSTIC REPORT ===")
    print(f"Total events in database: {Event.objects.count()}")
    print()
    
    if Event.objects.count() == 0:
        print("❌ No events found in database!")
        print("This explains the 404 error - event ID 5 doesn't exist.")
        return
    
    print("All events with their details:")
    for event in Event.objects.all():
        print(f"📅 ID: {event.id}")
        print(f"   Title: {event.title}")
        print(f"   Status: {event.status}")
        print(f"   Club: {event.club.name}")
        print(f"   Created by: {event.created_by}")
        print(f"   Date: {event.date_time}")
        print()
    
    print("Checking for Event ID 5:")
    try:
        event_5 = Event.objects.get(id=5)
        print(f"✅ Found Event ID 5: {event_5.title} (Status: {event_5.status})")
    except Event.DoesNotExist:
        print("❌ Event with ID 5 does not exist in database")
    
    print()
    print("Approved events only:")
    approved_events = Event.objects.filter(status='approved')
    if approved_events.exists():
        for event in approved_events:
            print(f"✅ ID: {event.id} | {event.title} | Status: {event.status}")
    else:
        print("❌ No approved events found")
    
    print()
    print("Event statuses breakdown:")
    statuses = Event.objects.values_list('status', flat=True)
    from collections import Counter
    status_counts = Counter(statuses)
    for status, count in status_counts.items():
        print(f"   {status}: {count}")

if __name__ == "__main__":
    main() 