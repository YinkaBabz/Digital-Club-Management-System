from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from leads.models import Club, MembershipRequest, UserProfile, ClubLeader
import random

User = get_user_model()

class Command(BaseCommand):
    help = 'Test the membership request alert system by creating sample data and requests'

    def add_arguments(self, parser):
        parser.add_argument(
            '--create-test-data',
            action='store_true',
            help='Create test users and clubs for testing',
        )
        parser.add_argument(
            '--simulate-requests',
            action='store_true',
            help='Simulate membership requests to test the alert system',
        )
        parser.add_argument(
            '--cleanup',
            action='store_true',
            help='Clean up test data',
        )

    def handle(self, *args, **options):
        if options['cleanup']:
            self.cleanup_test_data()
        
        if options['create_test_data']:
            self.create_test_data()
        
        if options['simulate_requests']:
            self.simulate_membership_requests()

    def create_test_data(self):
        """Create test users and clubs for testing the alert system"""
        self.stdout.write(self.style.SUCCESS('Creating test data...'))
        
        # Create admin user if doesn't exist
        admin_user, created = User.objects.get_or_create(
            username='test_admin',
            defaults={
                'email': 'admin@test.com',
                'is_organizor': True,
                'is_agent': False,
                'is_club_leader': False,
                'is_club_member': False,
                'first_name': 'Test',
                'last_name': 'Admin'
            }
        )
        if created:
            admin_user.set_password('testpass123')
            admin_user.save()
            self.stdout.write(f'Created admin user: {admin_user.username}')
        
        # Create test students
        student_names = [
            ('john_doe', 'John', 'Doe', 'john@test.com'),
            ('jane_smith', 'Jane', 'Smith', 'jane@test.com'),
            ('mike_wilson', 'Mike', 'Wilson', 'mike@test.com'),
            ('sarah_brown', 'Sarah', 'Brown', 'sarah@test.com'),
        ]
        
        students = []
        for username, first_name, last_name, email in student_names:
            student, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'is_organizor': False,
                    'is_agent': False,
                    'is_club_leader': False,
                    'is_club_member': True,
                    'first_name': first_name,
                    'last_name': last_name
                }
            )
            if created:
                student.set_password('testpass123')
                student.save()
                self.stdout.write(f'Created student: {student.username}')
            students.append(student)
        
        # Create test club leader
        leader_user, created = User.objects.get_or_create(
            username='club_leader',
            defaults={
                'email': 'leader@test.com',
                'is_organizor': False,
                'is_agent': False,
                'is_club_leader': True,
                'is_club_member': False,
                'first_name': 'Club',
                'last_name': 'Leader'
            }
        )
        if created:
            leader_user.set_password('testpass123')
            leader_user.save()
            self.stdout.write(f'Created club leader: {leader_user.username}')
        
        # Create ClubLeader instance
        club_leader, created = ClubLeader.objects.get_or_create(
            user=leader_user,
            defaults={
                'organization': admin_user.userprofile
            }
        )
        
        # Create test clubs
        club_data = [
            {
                'name': 'Photography Club',
                'description': 'A club for photography enthusiasts to share techniques and organize photo walks.',
                'mission_statement': 'To promote the art of photography and build a community of passionate photographers.',
                'contact_email': 'photo@test.com',
                'contact_phone': '+1-555-0101'
            },
            {
                'name': 'Coding Club',
                'description': 'Learn programming languages, work on projects, and participate in coding competitions.',
                'mission_statement': 'To foster programming skills and create innovative software solutions.',
                'contact_email': 'code@test.com',
                'contact_phone': '+1-555-0102'
            },
            {
                'name': 'Environmental Club',
                'description': 'Dedicated to environmental conservation and sustainability initiatives on campus.',
                'mission_statement': 'To promote environmental awareness and implement sustainable practices.',
                'contact_email': 'green@test.com',
                'contact_phone': '+1-555-0103'
            }
        ]
        
        clubs = []
        for club_info in club_data:
            club, created = Club.objects.get_or_create(
                name=club_info['name'],
                defaults={
                    **club_info,
                    'organization': admin_user.userprofile,
                    'created_by': admin_user,
                    'status': 'approved',
                    'approved_by': admin_user,
                    'approved_date': timezone.now(),
                    'leader': club_leader
                }
            )
            if created:
                self.stdout.write(f'Created club: {club.name}')
            clubs.append(club)
        
        self.stdout.write(self.style.SUCCESS('Test data creation completed!'))
        self.stdout.write(self.style.WARNING('Test login credentials:'))
        self.stdout.write(f'  Admin: test_admin / testpass123')
        self.stdout.write(f'  Leader: club_leader / testpass123')
        self.stdout.write(f'  Students: john_doe, jane_smith, mike_wilson, sarah_brown / testpass123')

    def simulate_membership_requests(self):
        """Simulate membership requests to test the alert system"""
        self.stdout.write(self.style.SUCCESS('Simulating membership requests...'))
        
        # Get test users and clubs
        try:
            students = User.objects.filter(username__in=['john_doe', 'jane_smith', 'mike_wilson', 'sarah_brown'])
            clubs = Club.objects.filter(name__in=['Photography Club', 'Coding Club', 'Environmental Club'])
            
            if not students.exists():
                self.stdout.write(self.style.ERROR('No test students found. Run with --create-test-data first.'))
                return
            
            if not clubs.exists():
                self.stdout.write(self.style.ERROR('No test clubs found. Run with --create-test-data first.'))
                return
            
            # Sample messages for membership requests
            sample_messages = [
                "I'm really passionate about photography and would love to join your club to improve my skills and meet like-minded people.",
                "I have experience in Python and JavaScript and would like to contribute to club projects while learning new technologies.",
                "I'm committed to environmental conservation and want to help organize sustainability initiatives on campus.",
                "I've been interested in this field for a while and think joining your club would be a great way to get more involved.",
                "I heard great things about your club from friends and would love to be part of the community.",
                ""  # Empty message to test that case
            ]
            
            requests_created = 0
            for student in students:
                # Each student requests to join 1-2 random clubs
                num_requests = random.randint(1, 2)
                selected_clubs = random.sample(list(clubs), num_requests)
                
                for club in selected_clubs:
                    # Check if request already exists
                    if not MembershipRequest.objects.filter(user=student, club=club).exists():
                        message = random.choice(sample_messages)
                        
                        MembershipRequest.objects.create(
                            user=student,
                            club=club,
                            message=message,
                            status='pending',
                            request_date=timezone.now()
                        )
                        
                        requests_created += 1
                        self.stdout.write(f'Created membership request: {student.username} -> {club.name}')
            
            self.stdout.write(self.style.SUCCESS(f'Created {requests_created} membership requests!'))
            self.stdout.write(self.style.WARNING('You can now:'))
            self.stdout.write('  1. Log in as a student and submit more requests to test the alert system')
            self.stdout.write('  2. Log in as admin to review and process the pending requests')
            self.stdout.write('  3. Check your email for notifications (if email is configured)')
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error simulating requests: {str(e)}'))

    def cleanup_test_data(self):
        """Clean up test data"""
        self.stdout.write(self.style.WARNING('Cleaning up test data...'))
        
        # Delete test membership requests
        test_users = User.objects.filter(username__in=[
            'test_admin', 'john_doe', 'jane_smith', 'mike_wilson', 'sarah_brown', 'club_leader'
        ])
        
        if test_users.exists():
            # Delete membership requests
            deleted_requests = MembershipRequest.objects.filter(user__in=test_users).delete()
            self.stdout.write(f'Deleted {deleted_requests[0]} membership requests')
            
            # Delete test clubs
            deleted_clubs = Club.objects.filter(created_by__in=test_users).delete()
            self.stdout.write(f'Deleted {deleted_clubs[0]} clubs')
            
            # Delete club leaders
            deleted_leaders = ClubLeader.objects.filter(user__in=test_users).delete()
            self.stdout.write(f'Deleted {deleted_leaders[0]} club leaders')
            
            # Delete test users and their profiles
            for user in test_users:
                if hasattr(user, 'userprofile'):
                    user.userprofile.delete()
                user.delete()
            
            self.stdout.write(self.style.SUCCESS('Test data cleanup completed!'))
        else:
            self.stdout.write(self.style.WARNING('No test data found to clean up.')) 