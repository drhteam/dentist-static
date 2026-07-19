import csv
import io
import logging
import re
from django.db import transaction
from django.http import HttpResponse
from .models import Lead, BlacklistedLead

logger = logging.getLogger(__name__)


class LeadImporter:
    """Handles CSV import and export for leads"""

    REQUIRED_FIELDS = ['email']
    OPTIONAL_FIELDS = ['first_name', 'last_name', 'company', 'phone', 'website', 'notes']
    ALL_FIELDS = REQUIRED_FIELDS + OPTIONAL_FIELDS

    def __init__(self):
        self.email_regex = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')

    def import_csv(self, file_path, campaign_id=None, imported_by=None):
        """
        Import leads from a CSV file.
        Returns import report with stats.
        """
        stats = {
            'total': 0,
            'imported': 0,
            'skipped_duplicates': 0,
            'skipped_invalid_email': 0,
            'skipped_blacklisted': 0,
            'errors': 0,
            'error_messages': [],
        }

        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                return self._process_rows(reader, campaign_id, imported_by, stats)
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(file_path, 'r', encoding='latin-1') as f:
                    reader = csv.DictReader(f)
                    return self._process_rows(reader, campaign_id, imported_by, stats)
            except Exception as e:
                stats['errors'] += 1
                stats['error_messages'].append(f"Encoding error: {str(e)}")
                return stats
        except FileNotFoundError:
            stats['errors'] += 1
            stats['error_messages'].append(f"File not found: {file_path}")
            return stats
        except Exception as e:
            stats['errors'] += 1
            stats['error_messages'].append(f"Unexpected error: {str(e)}")
            return stats

    def import_csv_from_content(self, content, campaign_id=None, imported_by=None):
        """
        Import leads from CSV content string.
        Returns import report with stats.
        """
        stats = {
            'total': 0,
            'imported': 0,
            'skipped_duplicates': 0,
            'skipped_invalid_email': 0,
            'skipped_blacklisted': 0,
            'errors': 0,
            'error_messages': [],
        }

        try:
            f = io.StringIO(content)
            reader = csv.DictReader(f)
            return self._process_rows(reader, campaign_id, imported_by, stats)
        except Exception as e:
            stats['errors'] += 1
            stats['error_messages'].append(f"Parse error: {str(e)}")
            return stats

    def export_csv(self, queryset):
        """
        Export leads to CSV.
        Returns HttpResponse with CSV content.
        """
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="leads_export.csv"'

        writer = csv.writer(response)
        writer.writerow(self.ALL_FIELDS + ['status', 'created_at'])

        for lead in queryset:
            writer.writerow([
                lead.email,
                lead.first_name or '',
                lead.last_name or '',
                lead.company or '',
                lead.phone or '',
                lead.website or '',
                lead.notes or '',
                lead.status or '',
                lead.created_at.isoformat() if lead.created_at else '',
            ])

        return response

    def _process_rows(self, reader, campaign_id, imported_by, stats):
        """Process CSV rows with transaction support"""
        campaign = None
        if campaign_id:
            from apps.campaigns.models import Campaign
            try:
                campaign = Campaign.objects.get(pk=campaign_id)
            except Campaign.DoesNotExist:
                stats['error_messages'].append(f"Campaign {campaign_id} not found")
                return stats

        leads_to_create = []
        blacklisted_emails = set(
            BlacklistedLead.objects.values_list('email', flat=True)
        )

        for row_num, row in enumerate(reader, start=2):
            stats['total'] += 1

            try:
                # Skip empty rows
                if not any(row.values()):
                    continue

                email = row.get('email', '').strip().lower()
                if not email:
                    stats['skipped_invalid_email'] += 1
                    continue

                # Validate email
                if not self._is_valid_email(email):
                    stats['skipped_invalid_email'] += 1
                    continue

                # Check blacklist
                if email in blacklisted_emails:
                    stats['skipped_blacklisted'] += 1
                    continue

                # Check duplicate in this batch
                if any(l.email == email for l in leads_to_create):
                    stats['skipped_duplicates'] += 1
                    continue

                # Check existing lead
                if Lead.objects.filter(email=email).exists():
                    stats['skipped_duplicates'] += 1
                    continue

                lead_data = {
                    'email': email,
                    'first_name': row.get('first_name', '').strip()[:100],
                    'last_name': row.get('last_name', '').strip()[:100],
                    'company': row.get('company', '').strip()[:200],
                    'phone': row.get('phone', '').strip()[:50],
                    'website': row.get('website', '').strip()[:200],
                    'notes': row.get('notes', '').strip()[:1000],
                }

                leads_to_create.append(Lead(**lead_data))

                # Bulk create in batches of 500
                if len(leads_to_create) >= 500:
                    self._bulk_create_leads(leads_to_create, campaign, stats)
                    leads_to_create = []

            except Exception as e:
                stats['errors'] += 1
                stats['error_messages'].append(f"Row {row_num}: {str(e)}")

        # Create remaining leads
        if leads_to_create:
            self._bulk_create_leads(leads_to_create, campaign, stats)

        return stats

    def _bulk_create_leads(self, leads_to_create, campaign, stats):
        """Bulk create leads and optionally associate with campaign"""
        try:
            with transaction.atomic():
                created_leads = Lead.objects.bulk_create(
                    leads_to_create,
                    ignore_conflicts=True,
                )
                batch_count = len(created_leads)
                stats['imported'] += batch_count

                # Associate with campaign if specified
                if campaign and created_leads:
                    campaign.leads.add(*created_leads)

                logger.info("Bulk created %d leads", batch_count)
        except Exception as e:
            stats['errors'] += len(leads_to_create)
            stats['error_messages'].append(f"Bulk create error: {str(e)}")
            # Fall back to individual creation
            for lead in leads_to_create:
                try:
                    lead.save()
                    stats['imported'] += 1
                    if campaign:
                        campaign.leads.add(lead)
                except Exception as e2:
                    stats['errors'] += 1
                    stats['error_messages'].append(
                        f"Failed to create {lead.email}: {str(e2)}"
                    )

    def _is_valid_email(self, email):
        """Validate email format"""
        if not email or len(email) > 254:
            return False
        return bool(self.email_regex.match(email))


# Module-level convenience functions
importer = LeadImporter()


def import_csv(file_path, campaign_id=None, imported_by=None):
    """Convenience function for CSV import"""
    return importer.import_csv(file_path, campaign_id, imported_by)


def export_csv(queryset):
    """Convenience function for CSV export"""
    return importer.export_csv(queryset)