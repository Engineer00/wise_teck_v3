"""Hide the two success stories that have only a one-line quote (Aima Asif, Noshaba), approved by the owner on
29 Nov 2026: the content checklist asks every published story for a full description, and a real person's story is
not invented. Only stories still exactly as seeded (published, no full text) are hidden, so a story the owner has
written in the admin stays live. Switch them back on in the admin once their full story is added."""

from django.db import migrations

SLUGS = ["aima-asif-web-development", "noshaba-digital-marketing"]


def hide(apps, schema_editor):
    SuccessStory = apps.get_model("core", "SuccessStory")
    SuccessStory.objects.filter(slug__in=SLUGS, is_active=True, description="").update(is_active=False)


def show(apps, schema_editor):
    SuccessStory = apps.get_model("core", "SuccessStory")
    SuccessStory.objects.filter(slug__in=SLUGS, description="").update(is_active=True)


class Migration(migrations.Migration):
    dependencies = [("core", "0020_publish_original_stories")]

    operations = [migrations.RunPython(hide, show)]
