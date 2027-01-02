"""Top banners: a button worded for its page, so it does not repeat the header's "Request a Quote".

Only banners whose button still has the words first published.
"""

from django.db import migrations

OLD = "Request a Quote"
ANY, PROJECT = "/contact/#quote", "/contact/?engagement=project#quote"
LABELS = {
    "home": "Tell Us What You Need",
    "services": "Discuss Your Project",
    "services/ai-automation": "Discuss an Automation",
    "services/e-commerce": "Discuss Your Store",
    "services/video-editing": "Discuss Your Video",
    "services/mobile-app": "Plan My App",
    "services/website-development": "Plan My Website",
    "engagement-models": "Ask Which Model Fits",
    "portfolio": "Start a Similar Project",
}


def banners(apps, slug, label):
    return apps.get_model("core", "Section").objects.filter(
        page__slug=slug, page__draft_of=None, layout__in=["home_hero", "page_hero"], button_label=label
    )


def forward(apps, schema_editor):
    for slug, new in LABELS.items():
        banners(apps, slug, OLD).update(button_label=new)
    # "Ask Which Model Fits" must not arrive with "one project" already ticked
    banners(apps, "engagement-models", LABELS["engagement-models"]).filter(button_url=PROJECT).update(button_url=ANY)


def back(apps, schema_editor):
    banners(apps, "engagement-models", LABELS["engagement-models"]).filter(button_url=ANY).update(button_url=PROJECT)
    for slug, new in LABELS.items():
        banners(apps, slug, new).update(button_label=OLD)


class Migration(migrations.Migration):
    dependencies = [("core", "0029_team_titles")]

    operations = [migrations.RunPython(forward, back)]
