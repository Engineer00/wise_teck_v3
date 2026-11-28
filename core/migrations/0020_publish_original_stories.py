"""Publish the four real success stories from the original site (approved by the owner on 28 Nov 2026).

They were seeded unpublished. Only stories that are still exactly as seeded (unpublished, no go-live time) are
switched on, so a story the owner has scheduled or edited in the admin is left alone. Reversing hides them again."""

from django.db import migrations

SLUGS = [
    "rimisha-ecommerce-self-earning",
    "kinza-assistant-account-manager",
    "noor-sayyam-assistant-manager",
    "umm-e-rubab-academic-excellence",
]


def publish(apps, schema_editor):
    SuccessStory = apps.get_model("core", "SuccessStory")
    SuccessStory.objects.filter(slug__in=SLUGS, is_active=False, publish_at__isnull=True).update(is_active=True)


def hide(apps, schema_editor):
    SuccessStory = apps.get_model("core", "SuccessStory")
    SuccessStory.objects.filter(slug__in=SLUGS).update(is_active=False)


class Migration(migrations.Migration):
    dependencies = [("core", "0019_lighthouse_run")]

    operations = [migrations.RunPython(publish, hide)]
