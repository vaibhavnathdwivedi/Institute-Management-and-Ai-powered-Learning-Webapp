from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("competitionhub", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="competitionquestion",
            name="image",
            field=models.ImageField(upload_to="questions/", null=True, blank=True),
        ),
    ]
