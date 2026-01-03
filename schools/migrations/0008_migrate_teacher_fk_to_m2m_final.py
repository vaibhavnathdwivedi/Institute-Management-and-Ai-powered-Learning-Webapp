from django.db import migrations

def copy_teacher_to_teachers(apps, schema_editor):
    """
    Copy data from the teacher ForeignKey to the teachers ManyToManyField.
    This ensures existing teacher assignments are preserved.
    """
    ClassAssessment = apps.get_model('schools', 'ClassAssessment')
    for ca in ClassAssessment.objects.exclude(teacher__isnull=True):
        if ca.teacher:  # Only proceed if teacher is not None
            print(f"Adding teacher {ca.teacher.email} to student {ca.account.email}")
            ca.teachers.add(ca.teacher)

class Migration(migrations.Migration):
    dependencies = [
        ('schools', '0007_migrate_teacher_fk_to_m2m'),  # The previous migration
    ]

    operations = [
        migrations.RunPython(copy_teacher_to_teachers, migrations.RunPython.noop),
    ]
