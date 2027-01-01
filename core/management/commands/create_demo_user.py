"""Create (or reset) the read-only demo account that prospective clients may use to look around the admin panel.

    py -3.13 manage.py create_demo_user --password "<new password>"            # username "demo"
    py -3.13 manage.py create_demo_user --username viewer --password "<...>"

The account is staff (so it can sign in) but not a superuser, and belongs to the "Demo viewer" group: every screen
opens, nothing can be saved, deleted or published, and contact-form messages are hidden (core/permissions.py).
Running it again resets the password. The password is never stored in the code; pass it on the command line or in
the DEMO_PASSWORD environment variable.
"""

import os

from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from core.permissions import DEMO_GROUP


class Command(BaseCommand):
    help = "Create or reset the read-only demo account for the admin panel."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="demo")
        parser.add_argument("--password", default=os.environ.get("DEMO_PASSWORD", ""))

    def handle(self, *args, username, password, **options):
        if not password:
            raise CommandError("Give a password with --password or the DEMO_PASSWORD environment variable.")
        existing = User.objects.filter(username=username).first()
        if existing is not None and (
            existing.is_superuser or (existing.is_staff and not existing.groups.filter(name=DEMO_GROUP).exists())
        ):
            raise CommandError(f"“{username}” is a real admin account; choose another username for the demo account.")
        user = existing or User(username=username)
        try:
            validate_password(password, user)
        except ValidationError as e:
            raise CommandError(" ".join(e.messages)) from e
        user.is_staff = True
        user.is_superuser = False
        user.is_active = True
        user.set_password(password)
        user.save()
        user.user_permissions.clear()
        group, _ = Group.objects.get_or_create(name=DEMO_GROUP)
        user.groups.set([group])
        verb = "Reset" if existing else "Created"
        self.stdout.write(self.style.SUCCESS(f"{verb} read-only demo account “{username}”."))
