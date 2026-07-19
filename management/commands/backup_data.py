"""Backup database data to JSON files"""
import os
import json
from datetime import datetime
from django.core.management.base import BaseCommand
from django.core import serializers
from django.utils import timezone
from django.apps import apps


class Command(BaseCommand):
    help = 'Backup database data to JSON files'

    def add_arguments(self, parser):
        parser.add_argument(
            '--leads-only',
            action='store_true',
            help='Backup leads only'
        )
        parser.add_argument(
            '--campaigns-only',
            action='store_true',
            help='Backup campaigns only'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Backup all data (default)'
        )
        parser.add_argument(
            '--dir',
            type=str,
            default='backups',
            help='Backup directory (default: backups/)'
        )

    def handle(self, *args, **options):
        backup_dir = options.get('dir', 'backups')
        os.makedirs(backup_dir, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Determine which models to backup
        models_to_backup = []

        if options.get('leads_only'):
            models_to_backup = [
                'leads.Lead',
                'leads.BlacklistedLead',
            ]
        elif options.get('campaigns_only'):
            models_to_backup = [
                'campaigns.Campaign',
                'campaigns.CampaignLead',
                'templates.EmailTemplate',
            ]
        else:  # --all or default
            models_to_backup = [
                'leads.Lead',
                'leads.BlacklistedLead',
                'templates.EmailTemplate',
                'campaigns.Campaign',
                'campaigns.CampaignLead',
                'email_engine.EmailLog',
                'email_engine.Bounce',
                'email_engine.Tracking',
                'unsubscribes.UnsubscribedLead',
                'webhooks.Webhook',
            ]

        self.stdout.write(f'Starting backup at {timestamp}')
        self.stdout.write(f'Models to backup: {len(models_to_backup)}')

        results = []

        for model_path in models_to_backup:
            try:
                app_label, model_name = model_path.split('.')
                model = apps.get_model(app_label, model_name)

                queryset = model.objects.all()
                count = queryset.count()

                if count == 0:
                    self.stdout.write(f'  Skipping {model_path} (empty)')
                    results.append({
                        'model': model_path,
                        'count': 0,
                        'file': None,
                        'status': 'skipped',
                    })
                    continue

                # Serialize to JSON
                data = serializers.serialize('json', queryset)
                filename = f'{model_name}_{timestamp}.json'
                filepath = os.path.join(backup_dir, filename)

                with open(filepath, 'w') as f:
                    f.write(data)

                self.stdout.write(self.style.SUCCESS(
                    f'  Backed up {model_path}: {count} records → {filename}'
                ))

                results.append({
                    'model': model_path,
                    'count': count,
                    'file': filename,
                    'status': 'success',
                })

            except Exception as e:
                self.stdout.write(self.style.ERROR(
                    f'  Failed to backup {model_path}: {str(e)}'
                ))
                results.append({
                    'model': model_path,
                    'count': 0,
                    'file': None,
                    'status': 'failed',
                    'error': str(e),
                })

        # Create backup manifest
        manifest = {
            'timestamp': timestamp,
            'created_at': timezone.now().isoformat(),
            'total_models': len(results),
            'success_count': sum(1 for r in results if r['status'] == 'success'),
            'skipped_count': sum(1 for r in results if r['status'] == 'skipped'),
            'failed_count': sum(1 for r in results if r['status'] == 'failed'),
            'results': results,
        }

        manifest_file = f'{backup_dir}/manifest_{timestamp}.json'
        with open(manifest_file, 'w') as f:
            json.dump(manifest, f, indent=2)

        total_records = sum(r['count'] for r in results)
        self.stdout.write(self.style.SUCCESS(
            f'\nBackup completed!\n'
            f'  Total records: {total_records}\n'
            f'  Manifest: {manifest_file}\n'
            f'  Directory: {backup_dir}/'
        ))