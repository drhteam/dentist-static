# management/commands/force_reset_admin.py
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
import os

class Command(BaseCommand):
    help = 'Force reset admin password based on environment variable'

    def handle(self, *args, **options):
        # Check if force reset is enabled
        if os.getenv('FORCE_RESET_ADMIN', 'False') == 'True':
            try:
                admin_user = User.objects.get(username='admin')
                admin_user.set_password(os.getenv('ADMIN_PASSWORD', 'admin123321admin'))
                admin_user.save()
                self.stdout.write(
                    self.style.SUCCESS(
                        'Admin password force reset successfully!'
                    )
                )
            except User.DoesNotExist:
                User.objects.create_superuser(
                    username='admin',
                    email=os.getenv('ADMIN_EMAIL', 'your_email@gmail.com'),
                    password=os.getenv('ADMIN_PASSWORD', 'admin123321admin')
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        'Admin user created successfully!'
                    )
                )
        else:
            self.stdout.write(
                self.style.WARNING(
                    'FORCE_RESET_ADMIN is not enabled. Skipping.'
                )
            )