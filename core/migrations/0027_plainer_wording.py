"""Plainer wording after the launch check (2 Jan 2027). Replaces only phrases that are still exactly as first
published, so anything reworded in the admin is left alone."""

from django.db import migrations

WORDING = [
    (
        'Choose “Help me choose” in the form and describe the problem. We will suggest a starting point.',
        'Leave the services empty in the form and describe the problem. We will suggest a starting point.',
    ),
    (
        'You set the priorities; we coordinate the person and agreed oversight.',
        'You set the priorities; we coordinate the arrangement.',
    ),
    (
        'Unused hours and overage approval',
        'Unused hours and approval for extra hours',
    ),
    (
        'Prioritised enhancements and regression tests',
        'Larger improvements, tested before release',
    ),
    (
        'Multi-workflow backlog, monitoring, test results',
        'Several workflows, with monitoring and test results',
    ),
    (
        'Larger prioritised store backlog',
        'A larger list of store work, in your order of priority',
    ),
    (
        'Larger agreed queue and review',
        'A larger video queue, reviewed with you',
    ),
    (
        'Insights | Wise Teck',
        'Digital Business Tips & Guides | Wise Teck',
    ),
    (
        'Practical business guidance about automation, store operations, video content and digital delivery.',
        'Practical guides for business owners on AI automation, online stores, video content and working safely with a digital supplier.',
    ),
    (
        'We built BOnline to turn it into a short list: choose a template',
        'We built BOnline to make it a few simple steps: choose a template',
    ),
]
FIELDS = {
    "Page": ("title", "meta_description"),
    "Section": ("subtitle", "body", "note", "list_items"),
    "Item": ("text", "bullets"),
    "Project": ("approach",),
}


def swap(apps, pairs):
    for name, fields in FIELDS.items():
        for obj in apps.get_model("core", name).objects.all():
            changed = []
            for field in fields:
                old = text = getattr(obj, field)
                for before, after in pairs:
                    text = text.replace(before, after)
                if text != old:
                    setattr(obj, field, text)
                    changed.append(field)
            if changed:
                obj.save(update_fields=changed)


def forward(apps, schema_editor):
    swap(apps, WORDING)


def back(apps, schema_editor):
    swap(apps, [(after, before) for before, after in WORDING])


class Migration(migrations.Migration):
    dependencies = [("core", "0026_project_tab")]

    operations = [migrations.RunPython(forward, back)]
