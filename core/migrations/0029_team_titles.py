"""Team: new titles for two people. Only when the title is still as first published."""

from django.db import migrations

TITLES = [
    ("Wasif Maqsood", "Head of AI Automation", "Head of AI"),
    ("Muhammad Asif", "Head of Video Editing", "Head of Video Production"),
]


def forward(apps, schema_editor):
    team = apps.get_model("core", "TeamMember").objects
    for name, old, new in TITLES:
        team.filter(name=name, designation=old).update(designation=new)


def back(apps, schema_editor):
    team = apps.get_model("core", "TeamMember").objects
    for name, old, new in TITLES:
        team.filter(name=name, designation=new).update(designation=old)


class Migration(migrations.Migration):
    dependencies = [("core", "0028_whatsapp_contact_card")]

    operations = [migrations.RunPython(forward, back)]
