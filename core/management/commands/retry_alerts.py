"""Send again the new-enquiry alerts that failed (mail server down). Safe to run from cron every few minutes."""

from django.core.management.base import BaseCommand

from core.models import ContactMessage
from core.views import notify_new_message


class Command(BaseCommand):
    help = "Retry the enquiry alert emails that could not be sent."

    def handle(self, *args, **options):
        waiting = ContactMessage.objects.filter(alert_pending=True)[:50]
        sent = sum(bool(notify_new_message(m)) for m in waiting)
        self.stdout.write(f"{sent} alert(s) sent.")
