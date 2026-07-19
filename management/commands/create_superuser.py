# management/commands/create_superuser.py
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
import os

class Command(BaseCommand):
    help = 'Create a superuser if it does not exist (controlled by environment variables)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            default='admin',
            help='Superuser username (default: admin)'
        )
        parser.add_argument(
            '--email',
            type=str,
            help='Superuser email (default: from ADMIN_EMAIL env var)'
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Superuser password (default: from ADMIN_PASSWORD env var)'
        )

    def handle(self, *args, **options):
        # Get values from environment variables or command line
        username = options.get('username', 'admin')
        email = options.get('email') or os.getenv('ADMIN_EMAIL', 'admin@example.com')
        password = options.get('password') or os.getenv('ADMIN_PASSWORD')

        # Check if auto-create is enabled
        auto_create = os.getenv('AUTO_CREATE_SUPERUSER', 'False') == 'True'

        if not auto_create:
            self.stdout.write(
                self.style.WARNING(
                    'AUTO_CREATE_SUPERUSER is not set to True. '
                    'Set this environment variable to True to auto-create.'
                )
            )
            return

        try:
            if User.objects.filter(username=username).exists():
                self.stdout.write(
                    self.style.WARNING(f"Superuser '{username}' already exists.")
                )
                return

            if not password:
                self.stdout.write(
                    self.style.ERROR(
                        'Password is required. Set ADMIN_PASSWORD environment '
                        'variable or use --password flag.'
                    )
                )
                return

            User.objects.create_superuser(
                username=username,
                email=email,
                password=password
            )
            self.stdout.write(
                self.style.SUCCESS(f"Superuser '{username}' created successfully!")
            )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"Superuser creation failed: {e}")
            )
            raise