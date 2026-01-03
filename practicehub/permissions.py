from django.contrib.auth.decorators import user_passes_test

def in_group(name):
    return user_passes_test(lambda u: u.is_authenticated and u.groups.filter(name=name).exists())

is_principal = in_group("Principal")
is_teacher = in_group("Teacher")
is_student = in_group("Student")
