from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from leads.models import UserProfile

User = get_user_model()

class Command(BaseCommand):
    help = 'Create supreme admin user with username "joel" and password "b1498725"'

    def handle(self, *args, **options):
        username = 'joel'
        password = 'b1498725'
        
        # Check if user already exists
        if User.objects.filter(username=username).exists():
            user = User.objects.get(username=username)
            self.stdout.write(
                self.style.WARNING(f'User "{username}" already exists. Updating permissions...')
            )
        else:
            # Create the user
            user = User.objects.create_user(
                username=username,
                password=password,
                email='joel@activitycenter.edu',
                first_name='Joel',
                last_name='Supreme Admin'
            )
            self.stdout.write(
                self.style.SUCCESS(f'Successfully created user "{username}"')
            )
        
        # Set supreme admin privileges
        user.is_superuser = True
        user.is_staff = True
        user.is_activity_center_staff = True
        user.is_supreme_admin = True  # New supreme admin flag
        user.save()
        
        # Ensure UserProfile exists
        profile, created = UserProfile.objects.get_or_create(user=user)
        if created:
            self.stdout.write(
                self.style.SUCCESS(f'Created UserProfile for "{username}"')
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Supreme Admin "{username}" is ready with full system privileges:\n'
                f'- Superuser: {user.is_superuser}\n'
                f'- Staff: {user.is_staff}\n'
                f'- Activity Center Staff: {user.is_activity_center_staff}\n'
                f'- Supreme Admin: {user.is_supreme_admin}\n'
                f'- Login URL: /login/?admin=true'
            )
        ) 