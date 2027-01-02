"""Team: show the two developers again, after the department heads, in the same short card style."""

from django.db import migrations

OLD, NEW = "The people who lead the work at Wise Teck.", "The people behind the work at Wise Teck."
PEOPLE = [("Hamza Arif", 50), ("Muhammad Abdul Rehman", 60)]
NAMES = [name for name, _ in PEOPLE]


def sections(apps):
    return apps.get_model("core", "Section").objects.filter(page__slug="about", page__draft_of=None, layout="team")


def show(apps, schema_editor):
    team = apps.get_model("core", "TeamMember").objects
    for name, order in PEOPLE:
        team.filter(name=name, is_active=False).update(is_active=True, display_order=order, short_description="", service="")

    team.filter(name__in=NAMES, designation="Junior Developer").update(designation="Developer")
    sections(apps).filter(subtitle=OLD).update(subtitle=NEW)


def hide(apps, schema_editor):
    team = apps.get_model("core", "TeamMember").objects
    team.filter(name__in=NAMES).update(is_active=False)
    team.filter(name__in=NAMES, designation="Developer").update(designation="Junior Developer")
    sections(apps).filter(subtitle=NEW).update(subtitle=OLD)


class Migration(migrations.Migration):
    dependencies = [("core", "0031_about_ceo")]

    operations = [migrations.RunPython(show, hide)]
