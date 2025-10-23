from django.core.management.base import BaseCommand
from django.db.models import Count
from leads.models import Event
from datetime import timedelta


class Command(BaseCommand):
    help = 'Clean up duplicate events in the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )
        parser.add_argument(
            '--auto-confirm',
            action='store_true',
            help='Automatically confirm deletions without prompting',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔍 Scanning for duplicate events...'))
        
        # Find potential duplicates
        duplicates_found = []
        all_events = Event.objects.all().order_by('club', 'title', 'date_time')
        
        for event in all_events:
            # Check for events with same title, club, and similar time (within 1 hour)
            time_window_start = event.date_time - timedelta(hours=1)
            time_window_end = event.date_time + timedelta(hours=1)
            
            similar_events = Event.objects.filter(
                club=event.club,
                title__iexact=event.title,
                date_time__range=(time_window_start, time_window_end)
            ).exclude(id=event.id)
            
            if similar_events.exists():
                duplicates_found.append({
                    'original': event,
                    'duplicates': list(similar_events)
                })
        
        if not duplicates_found:
            self.stdout.write(self.style.SUCCESS('✅ No duplicate events found!'))
            return
        
        self.stdout.write(
            self.style.WARNING(f'⚠️ Found {len(duplicates_found)} sets of potential duplicate events:')
        )
        
        total_to_delete = 0
        for i, duplicate_set in enumerate(duplicates_found, 1):
            original = duplicate_set['original']
            duplicates = duplicate_set['duplicates']
            
            self.stdout.write(f'\n📋 Duplicate Set #{i}:')
            self.stdout.write(f'   Original: "{original.title}" (ID: {original.id})')
            self.stdout.write(f'   Club: {original.club.name}')
            self.stdout.write(f'   Date: {original.date_time}')
            self.stdout.write(f'   Status: {original.status}')
            self.stdout.write(f'   Created: {original.created_date}')
            
            self.stdout.write(f'\n   🔄 Duplicates to remove:')
            for dup in duplicates:
                self.stdout.write(f'      - "{dup.title}" (ID: {dup.id}, Status: {dup.status}, Created: {dup.created_date})')
                total_to_delete += 1
        
        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING(f'\n🔍 DRY RUN: Would delete {total_to_delete} duplicate events')
            )
            return
        
        # Confirm deletion
        if not options['auto_confirm']:
            confirm = input(f'\n❓ Delete {total_to_delete} duplicate events? (y/N): ')
            if confirm.lower() != 'y':
                self.stdout.write(self.style.WARNING('❌ Operation cancelled'))
                return
        
        # Delete duplicates (keep the oldest/first created)
        deleted_count = 0
        for duplicate_set in duplicates_found:
            duplicates = duplicate_set['duplicates']
            
            # Sort by creation date and keep the oldest
            duplicates_sorted = sorted(duplicates, key=lambda x: x.created_date, reverse=True)
            
            for dup in duplicates_sorted[:-1] if len(duplicates_sorted) > 1 else duplicates_sorted:
                self.stdout.write(f'🗑️ Deleting: "{dup.title}" (ID: {dup.id})')
                dup.delete()
                deleted_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(f'✅ Successfully deleted {deleted_count} duplicate events!')
        )
        
        # Final verification
        remaining_events = Event.objects.count()
        self.stdout.write(f'📊 Total events remaining: {remaining_events}') 