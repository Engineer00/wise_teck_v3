"""Private trials for the demo account (Vercel demo copy only, see VERCEL.md).

When DEMO_PRIVATE_TRIALS is on, everyone who signs in with the demo account gets a private copy of the site's
content: its own PostgreSQL schema holding a copy of every content table (pages, sections, menu, settings...).
While their session lasts, every request they make (admin panel, previews and the public pages) reads and
writes that copy through the connection's search_path, so they can change anything and see it on the site while
nobody else does. Visitor statistics, sign-in attempts, Lighthouse results and contact messages are not copied:
they stay in the shared tables. Copies are dropped after DEMO_TRIAL_HOURS.

Off (the default, and always on SQLite) nothing here runs and the demo account stays read-only.
"""

import re
import secrets
import time

from django.apps import apps
from django.conf import settings
from django.db import connection, transaction

SESSION_KEY = "demo_trial_schema"
PREFIX = "trial_"
_NAME = re.compile(r"^trial_(\d{10})_[0-9a-f]{12}$")
# Shared on purpose: visitor statistics, sign-in throttling, Lighthouse results and contact messages
NOT_COPIED = {"ContactMessage", "DailyVisit", "DailyVisitor", "Attempt", "LighthouseRun"}
MAX_TRIALS = 60  # most copies kept at once; the oldest go first


def enabled():
    return bool(getattr(settings, "DEMO_PRIVATE_TRIALS", False)) and connection.vendor == "postgresql"


def hours():
    return int(getattr(settings, "DEMO_TRIAL_HOURS", 6))


def content_tables():
    """Every table of the site's content, including many-to-many link tables, in a stable order."""
    tables = []
    for model in apps.get_app_config("core").get_models(include_auto_created=True):
        if model._meta.object_name in NOT_COPIED or not model._meta.managed:
            continue
        tables.append(model._meta.db_table)
    return sorted(set(tables))


def valid_name(name):
    return bool(name and _NAME.match(name))


def _q(name):
    return connection.ops.quote_name(name)


def exists(name):
    if not valid_name(name):
        return False
    with connection.cursor() as c:
        c.execute("SELECT 1 FROM information_schema.schemata WHERE schema_name = %s", [name])
        return c.fetchone() is not None


def all_trials():
    with connection.cursor() as c:
        c.execute("SELECT schema_name FROM information_schema.schemata WHERE schema_name LIKE 'trial\\_%%'")
        return sorted(n for (n,) in c.fetchall() if valid_name(n))


def drop(name):
    if valid_name(name):
        with connection.cursor() as c:
            c.execute(f"DROP SCHEMA IF EXISTS {_q(name)} CASCADE")


def clean_up(now=None):
    """Drop copies older than DEMO_TRIAL_HOURS, and the oldest ones beyond MAX_TRIALS."""
    now = int(now or time.time())
    names = all_trials()  # sorted oldest first: the name starts with its creation time
    for i, name in enumerate(names):
        too_old = now - int(_NAME.match(name).group(1)) > hours() * 3600
        if too_old or len(names) - i >= MAX_TRIALS:
            drop(name)


def create():
    """Make a new private copy of the content and return its schema name."""
    clean_up()
    name = f"{PREFIX}{int(time.time())}_{secrets.token_hex(6)}"
    with transaction.atomic(), connection.cursor() as c:
        c.execute(f"CREATE SCHEMA {_q(name)}")
        for table in content_tables():
            new = f"{_q(name)}.{_q(table)}"
            c.execute(
                f"CREATE TABLE {new} (LIKE public.{_q(table)} "
                "INCLUDING DEFAULTS INCLUDING CONSTRAINTS INCLUDING INDEXES INCLUDING IDENTITY)"
            )
            c.execute(f"INSERT INTO {new} OVERRIDING SYSTEM VALUE SELECT * FROM public.{_q(table)}")
            # New rows must not reuse the ids just copied: move this copy's own id counter past them
            c.execute("SELECT pg_get_serial_sequence(%s, 'id')", [f"{name}.{table}"])
            seq = c.fetchone()[0]
            if seq:
                c.execute(f"SELECT setval(%s, COALESCE((SELECT MAX(id) FROM {new}), 0) + 1, false)", [seq])
    return name


def activate(name):
    with connection.cursor() as c:
        c.execute(f"SET search_path TO {_q(name)}, public")


def deactivate():
    with connection.cursor() as c:
        c.execute("SET search_path TO public")


def active(request):
    """The private copy this request works in, or None."""
    return getattr(request, "demo_trial", None)


class DemoTrialMiddleware:
    """Gives each demo sign-in its own private copy of the content and points the request at it."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.demo_trial = None
        if not enabled():
            return self.get_response(request)
        from django.contrib import messages

        from .permissions import TRIAL_NOTICE, is_demo

        deactivate()  # a reused connection must never keep another visitor's copy
        name = request.session.get(SESSION_KEY)
        if name and not exists(name):
            name = None
        if not name and is_demo(request.user):
            name = create()
            request.session[SESSION_KEY] = name
            messages.info(request, TRIAL_NOTICE.format(hours=hours()))
        if name:
            request.demo_trial = name
            activate(name)
        try:
            return self.get_response(request)
        finally:
            if name:
                deactivate()
