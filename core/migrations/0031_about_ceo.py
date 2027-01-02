"""About: a section on the Chief Executive, above the team. Added once, only where the page still has its team section.

Facts from wise.edu.pk (CEO Message, Founder / Co-Founder).
"""

from django.db import migrations

TITLE = "Led by Prof. Hamda Tariq"
FIELDS = {
    "layout": "split",
    "anchor": "ceo",
    "eyebrow": "Our Chief Executive",
    "title": TITLE,
    "highlight": "Prof. Hamda Tariq",
    "body": "Prof. Hamda Tariq is the Chief Executive of Wise Teck. An educationist and co-founder of WISE Education "
    "Society, she has worked since 1991 to help young people earn from practical skills.\n\n"
    "She started the WISE Self-Earning Village so that students could earn while they study. Wise Teck is part of that "
    "work: a team that delivers real digital projects for businesses.",
    "visual": "photo",
    "image": "seed/team/hamda-tariq.jpg",
    "image_alt": "Prof. Hamda Tariq, Chief Executive of Wise Teck, at her desk",
}


def add(apps, schema_editor):
    Section = apps.get_model("core", "Section")
    about = Section.objects.filter(page__slug="about", page__draft_of=None)
    team = about.filter(layout="team").first()
    if team and not about.filter(title=TITLE).exists():
        Section.objects.create(page_id=team.page_id, order=team.order - 5, **FIELDS)


def remove(apps, schema_editor):
    apps.get_model("core", "Section").objects.filter(page__slug="about", title=TITLE).delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0030_banner_buttons")]

    operations = [migrations.RunPython(add, remove)]
