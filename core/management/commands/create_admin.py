from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import UserProfile
from django.conf import settings


class Command(BaseCommand):
    help = 'Create admin user with specified email'
    
    def add_arguments(self, parser):
        parser.add_argument('--email', type=str, help='Admin email address')
        parser.add_argument('--password', type=str, help='Admin password')
        parser.add_argument('--first-name', type=str, help='Admin first name')
        parser.add_argument('--last-name', type=str, help='Admin last name')
    
    def handle(self, *args, **options):
        email = options.get('email') or settings.ADMIN_EMAIL
        password = options.get('password') or 'admin123'
        first_name = options.get('first_name') or 'Admin'
        last_name = options.get('last_name') or 'User'
        
        # Check if user already exists
        if User.objects.filter(email=email).exists():
            self.stdout.write(
                self.style.WARNING(f'User with email {email} already exists')
            )
            return
        
        # Create superuser
        user = User.objects.create_superuser(
            username=email.split('@')[0],
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )
        
        # Create user profile
        UserProfile.objects.create(
            user=user,
            phone='+254700000000',  # Default phone
            is_verified=True,
            role='user'
        )
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully created admin user: {email}')
        )
        self.stdout.write(
            self.style.SUCCESS(f'Password: {password}')
        )