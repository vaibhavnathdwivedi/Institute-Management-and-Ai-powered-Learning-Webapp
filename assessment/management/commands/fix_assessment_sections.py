from collections import defaultdict

from django.core.management.base import BaseCommand

from assessment.models import AssessmentStore
from schools.models import ClassAssessment


class Command(BaseCommand):
    help = "Normalize assessment sections so student dashboards can see newly created entries."

    def handle(self, *args, **options):
        assignment_map = defaultdict(dict)

        for assignment in ClassAssessment.objects.filter(
            teacher__isnull=False
        ).values("teacher_id", "standard", "section"):
            assignment_map[assignment["teacher_id"]][assignment["standard"]] = assignment[
                "section"
            ]

        updates = 0
        defaults_used = 0

        for assessment in AssessmentStore.objects.all():
            current_section = (assessment.section or "").strip()
            expected = assignment_map.get(assessment.teacher_id, {}).get(
                assessment.standard
            )

            needs_update = (
                not current_section
                or current_section == str(assessment.standard)
                or not current_section.isalpha()
            )

            if not needs_update:
                continue

            if expected:
                assessment.section = expected
            else:
                assessment.section = "A"
                defaults_used += 1

            assessment.save(update_fields=["section"])
            updates += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Updated sections for {updates} assessments "
                f"({defaults_used} used default fallback)."
            )
        )
