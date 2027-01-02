"""Contact page: a WhatsApp card of its own, beside the phone card. Only when the card is still as first published."""

from django.db import migrations


def split(apps, schema_editor):
    Item = apps.get_model("core", "Item")
    for card in Item.objects.filter(title="Call or WhatsApp", text="{phone}", section__layout="quote_form"):
        Item.objects.create(
            section_id=card.section_id,
            order=card.order + 5,
            is_active=card.is_active,
            icon="fa-whatsapp",
            title="WhatsApp",
            text="{whatsapp}",
        )
        card.title = "Call"
        card.save(update_fields=["title"])


def join(apps, schema_editor):
    Item = apps.get_model("core", "Item")
    for card in Item.objects.filter(title="WhatsApp", text="{whatsapp}", section__layout="quote_form"):
        Item.objects.filter(section_id=card.section_id, title="Call", text="{phone}").update(title="Call or WhatsApp")
        card.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0027_plainer_wording")]

    operations = [migrations.RunPython(split, join)]
