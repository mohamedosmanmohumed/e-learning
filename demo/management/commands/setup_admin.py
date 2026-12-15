from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()

class Command(BaseCommand):
    help = 'Create or update admin user with specified credentials'

    def handle(self, *args, **options):
        # Delete the old user 'mohamed' if it exists
        old_username = 'mohamed'
        try:
            old_user = User.objects.get(username=old_username)
            old_user.delete()
            self.stdout.write(self.style.WARNING(f'Old user "{old_username}" deleted successfully.'))
        except User.DoesNotExist:
            self.stdout.write(self.style.WARNING(f'Old user "{old_username}" does not exist.'))
        
        # Create new admin user
        username = 'admin'
        password = 'admin123'
        
        try:
            user = User.objects.get(username=username)
            user.set_password(password)
            user.is_staff = True
            user.is_superuser = True
            user.save()
            self.stdout.write(self.style.SUCCESS(f'Admin user "{username}" password updated successfully.'))
        except User.DoesNotExist:
            User.objects.create_superuser(
                username=username,
                email='',
                password=password
            )
            self.stdout.write(self.style.SUCCESS(f'Admin user "{username}" created successfully.'))
        
        self.stdout.write(self.style.WARNING(f'Username: {username}'))
        self.stdout.write(self.style.WARNING(f'Password: {password}'))