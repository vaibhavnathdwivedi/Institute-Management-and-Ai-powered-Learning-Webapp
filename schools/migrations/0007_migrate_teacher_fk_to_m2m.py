from django.db import migrations

def copy_teacher_to_teachers(apps, schema_editor):
    ClassAssessment = apps.get_model('schools', 'ClassAssessment')
    for ca in ClassAssessment.objects.exclude(teacher__isnull=True):
        if ca.teacher:  # Only add if teacher exists
            ca.teachers.add(ca.teacher)

def reverse_migration(apps, schema_editor):
    # This is a one-way migration, but we need to provide a reverse function
    pass

class Migration(migrations.Migration):
    dependencies = [
        ('schools', '0006_classassessment_teachers_and_more'),
    ]
    operations = [
        migrations.RunPython(copy_teacher_to_teachers, reverse_migration),
    ]
