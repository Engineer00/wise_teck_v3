"""Private trials for the demo account (core/trial.py): each demo sign-in edits its own copy of the content."""

import time
import unittest
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import connection
from django.test import Client, override_settings

from core import trial
from core.models import ContactMessage, Page, Section

from .base import SeededTestCase, section_post

PASSWORD = "Demo-viewer-2026!"


def demo_client():
    c = Client()
    r = c.post("/admin/login/", {"username": "demo", "password": PASSWORD})
    assert r.status_code == 302, r.status_code
    return c


class TrialsOffTest(SeededTestCase):
    """Without PostgreSQL, or with the setting off, the demo account stays read-only."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        call_command("create_demo_user", password=PASSWORD, stdout=StringIO())

    @override_settings(DEMO_PRIVATE_TRIALS=False)
    def test_off_by_default_demo_saves_nothing(self):
        self.assertFalse(trial.enabled())
        d = demo_client()
        s = Section.objects.get(page__slug="home", layout="home_hero")
        r = d.post(f"/admin/sections/{s.pk}/change/", section_post(s, title="Changed By Demo"))
        s.refresh_from_db()
        self.assertNotEqual(s.title, "Changed By Demo")
        self.assertContains(d.get(r["Location"]), "nothing you change is saved")

    @unittest.skipIf(connection.vendor == "postgresql", "SQLite only")
    @override_settings(DEMO_PRIVATE_TRIALS=True)
    def test_needs_postgresql(self):
        self.assertFalse(trial.enabled())
        d = demo_client()
        count = Page.objects.count()
        d.post("/admin/pages/add/", {"title": "Demo Page", "slug": "demo-page", "is_active": "on"})
        self.assertEqual(Page.objects.count(), count)


@unittest.skipUnless(connection.vendor == "postgresql", "private trials need PostgreSQL schemas")
@override_settings(DEMO_PRIVATE_TRIALS=True, DEMO_TRIAL_HOURS=6)
class PrivateTrialTest(SeededTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        call_command("create_demo_user", password=PASSWORD, stdout=StringIO())
        ContactMessage.objects.create(name="Private Visitor", email="private@example.com", message="Call me")

    def tearDown(self):
        trial.deactivate()
        for name in trial.all_trials():
            trial.drop(name)

    def test_sign_in_gets_a_private_copy(self):
        d = demo_client()
        r = d.get("/admin/", follow=True)
        name = d.session[trial.SESSION_KEY]
        self.assertTrue(trial.exists(name))
        self.assertContains(r, "your own private copy")
        self.assertNotContains(r, "nothing you change is saved")
        self.assertEqual(set(trial.content_tables()) & {"core_contactmessage", "core_dailyvisit"}, set())

    def test_changes_show_only_to_that_visitor(self):
        d = demo_client()
        d.get("/admin/")
        s = Section.objects.get(page__slug="home", layout="home_hero")
        r = d.post(f"/admin/sections/{s.pk}/change/", section_post(s, title="My Private Headline"))
        self.assertEqual(r.status_code, 302)
        # the visitor sees it in the admin and on the public site
        self.assertContains(d.get("/"), "My Private Headline")
        # the shared content, other visitors and a second demo visitor do not
        s.refresh_from_db()
        self.assertNotEqual(s.title, "My Private Headline")
        self.assertNotContains(Client().get("/"), "My Private Headline")
        other = demo_client()
        other.get("/admin/")
        self.assertNotEqual(other.session[trial.SESSION_KEY], d.session[trial.SESSION_KEY])
        self.assertNotContains(other.get("/"), "My Private Headline")

    def test_new_pages_stay_private(self):
        d = demo_client()
        d.get("/admin/")
        count = Page.objects.count()
        d.post("/admin/pages/add/", {"title": "Demo Page", "slug": "demo-page", "is_active": "on"})
        self.assertEqual(Page.objects.count(), count)
        trial.activate(d.session[trial.SESSION_KEY])
        try:
            self.assertTrue(Page.objects.filter(slug="demo-page").exists())
            self.assertEqual(Page.objects.count(), count + 1)  # new ids do not clash with the copied ones
        finally:
            trial.deactivate()

    def test_messages_stay_hidden_and_uploads_are_off(self):
        d = demo_client()
        d.get("/admin/")
        msg = ContactMessage.objects.get(name="Private Visitor")
        self.assertEqual(d.post(f"/admin/messages/{msg.pk}/toggle-read/").status_code, 404)
        msg.refresh_from_db()
        self.assertFalse(msg.is_read)
        self.assertEqual(d.get("/admin/messages/").status_code, 404)
        s = Section.objects.get(page__slug="home", layout="home_hero")
        data = section_post(s, title="With Photo")
        data["image"] = SimpleUploadedFile("x.png", b"\x89PNG\r\n\x1a\n", content_type="image/png")
        r = d.post(f"/admin/sections/{s.pk}/change/", data)
        self.assertContains(d.get(r["Location"]), "Photo uploads are switched off")

    def test_real_admins_are_never_in_a_copy(self):
        get_user_model().objects.create_superuser("boss", "boss@example.com", "Boss-pass-2026!")
        a = Client()
        a.post("/admin/login/", {"username": "boss", "password": "Boss-pass-2026!"})
        a.get("/admin/")
        self.assertNotIn(trial.SESSION_KEY, a.session)
        self.assertEqual(trial.all_trials(), [])

    def test_old_copies_are_dropped(self):
        name = trial.create()
        trial.clean_up(now=time.time() + 5 * 3600)
        self.assertTrue(trial.exists(name))
        trial.clean_up(now=time.time() + 7 * 3600)
        self.assertFalse(trial.exists(name))

    def test_expired_copy_is_replaced(self):
        d = demo_client()
        d.get("/admin/")
        first = d.session[trial.SESSION_KEY]
        trial.drop(first)
        d.get("/admin/")
        self.assertNotEqual(d.session[trial.SESSION_KEY], first)
