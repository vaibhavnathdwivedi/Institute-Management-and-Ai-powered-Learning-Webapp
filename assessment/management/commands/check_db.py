from django.core.management.base import BaseCommand
from django.db import connection

class Command(BaseCommand):
    help = 'Check the database schema for the AssessmentStore model'

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            # For PostgreSQL
            cursor.execute("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_name = 'assessment_assessmentstore'
                ORDER BY ordinal_position;
            """)
            columns = cursor.fetchall()

            self.stdout.write(self.style.SUCCESS("AssessmentStore table schema:"))
            self.stdout.write("-" * 80)
            self.stdout.write(f"{'Column':<30} {'Type':<20} {'Nullable':<10} {'Default'}")
            self.stdout.write("-" * 80)

            for col in columns:
                column_name, data_type, is_nullable, column_default = col
                self.stdout.write(
                    f"{column_name:<30} {data_type:<20} {is_nullable:<10} {column_default or 'NULL'}"
                )

            # Check for specific columns
            column_names = [col[0] for col in columns]
            self.stdout.write("\n" + "=" * 50)
            self.stdout.write("Important Column Checks:")
            self.stdout.write("-" * 50)
            self.stdout.write(f"assessment_name exists: {'assessment_name' in column_names}")
            self.stdout.write(f"assessment_description exists: {'assessment_description' in column_names}")
            self.stdout.write(f"competition exists: {'competition' in column_names}")
            self.stdout.write("=" * 50)
