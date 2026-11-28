"""Admin panel additions: users and roles, bulk actions, drag-and-drop ordering, media library."""

import io
import shutil
import tempfile
from pathlib import Path

from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, override_settings
from PIL import Image

from core.models import ContactMessage, Page, Revision, Section, SuccessStory, TeamMember

from .base import SeededTestCase

STRONG = "Violet-River-Lantern-42"


class UsersTest(SeededTestCase):
    def editor_client(self):
        editor = User.objects.create_user("editor", "e@example.com", STRONG, is_staff=True)
        c = Client()
        c.force_login(editor)
        return c, editor

    def test_only_admins_manage_users(self):
        c, _ = self.editor_client()
        r = c.get("/admin/users/")
        self.assertRedirects(r, "/admin/", fetch_redirect_response=False)
        self.assertNotContains(c.get("/admin/"), 'href="/admin/users/"')  # no sidebar link for editors
        a = self.admin_client()
        self.assertContains(a.get("/admin/users/"), "tester")
        self.assertContains(a.get("/admin/"), 'href="/admin/users/"')

    def test_create_user_with_role_and_password_rules(self):
        a = self.admin_client()
        data = {"username": "sara", "email": "s@example.com", "role": "editor", "is_active": "on"}
        r = a.post("/admin/users/add/", dict(data, password1="sara", password2="sara"))
        self.assertContains(r, "ap-error")  # too short / like the username
        self.assertFalse(User.objects.filter(username="sara").exists())
        r = a.post("/admin/users/add/", dict(data, password1=STRONG, password2=STRONG))
        self.assertRedirects(r, "/admin/users/", fetch_redirect_response=False)
        sara = User.objects.get(username="sara")
        self.assertTrue(sara.is_staff and not sara.is_superuser and sara.check_password(STRONG))
        r = a.post(f"/admin/users/{sara.pk}/change/", dict(data, role="admin", password1="", password2=""))
        sara.refresh_from_db()
        self.assertTrue(sara.is_superuser and sara.check_password(STRONG))  # empty password = keep it

    def test_the_last_admin_cannot_be_removed(self):
        a = self.admin_client()
        me = self.admin_user
        # own role and "can sign in" are locked; deleting yourself is refused
        a.post(f"/admin/users/{me.pk}/change/", {"username": me.username, "role": "editor"})
        me.refresh_from_db()
        self.assertTrue(me.is_superuser and me.is_active)
        self.assertContains(a.post(f"/admin/users/{me.pk}/delete/"), "cannot delete your own account")
        self.assertTrue(User.objects.filter(pk=me.pk).exists())

    def test_deleting_a_user_keeps_their_history(self):
        _, editor = self.editor_client()
        story = SuccessStory.objects.first()
        Revision.objects.create(
            content_type=ContentType.objects.get_for_model(story),
            object_id=story.pk,
            data={},
            reason="test",
            user=editor,
        )
        self.admin_client().post(f"/admin/users/{editor.pk}/delete/")
        self.assertFalse(User.objects.filter(pk=editor.pk).exists())
        self.assertTrue(Revision.objects.filter(reason="test", user__isnull=True).exists())


class BulkAndOrderTest(SeededTestCase):
    def test_bulk_hide_keeps_history(self):
        a = self.admin_client()
        ids = list(SuccessStory.objects.filter(is_active=True).values_list("pk", flat=True)[:2])
        before = Revision.objects.count()
        r = a.post("/admin/success-stories/bulk/", {"action": "hide", "ids": ids})
        self.assertEqual(r.status_code, 302)
        self.assertFalse(SuccessStory.objects.filter(pk__in=ids, is_active=True).exists())
        self.assertEqual(Revision.objects.count(), before + 2)
        self.assertContains(a.get("/admin/success-stories/"), "data-bulk-item")

    def test_bulk_messages_and_no_bulk_page_delete(self):
        a = self.admin_client()
        m = [ContactMessage.objects.create(name=f"N{i}", phone="1", message="hi") for i in range(3)]
        a.post("/admin/messages/bulk/", {"action": "read", "ids": [x.pk for x in m]})
        self.assertEqual(ContactMessage.objects.filter(is_read=True).count(), 3)
        a.post("/admin/messages/bulk/", {"action": "delete", "ids": [m[0].pk]})
        self.assertEqual(ContactMessage.objects.count(), 2)
        page = Page.objects.get(slug="placement")
        a.post("/admin/pages/bulk/", {"action": "delete", "ids": [page.pk]})
        self.assertTrue(Page.objects.filter(pk=page.pk).exists())  # pages are deleted one at a time only

    def test_drag_and_drop_order(self):
        a = self.admin_client()
        ids = list(TeamMember.objects.values_list("pk", flat=True))[::-1]
        self.assertEqual(a.post("/admin/team/reorder/", {"ids": ids}).json(), {"ok": True})
        self.assertEqual(list(TeamMember.objects.values_list("pk", flat=True)), ids)
        self.assertEqual(a.post("/admin/team/reorder/", {"ids": ids[1:]}).status_code, 409)  # stale list
        self.assertEqual(a.post("/admin/pages/reorder/", {"ids": [1]}).status_code, 400)  # not sortable
        self.assertContains(a.get("/admin/team/"), "data-sort-url")
        self.assertNotContains(a.get("/admin/team/?q=a"), "data-sort-url")  # only on the whole list

    def test_reorder_sections_is_kept_in_history(self):
        page = Page.objects.get(slug="about")
        ids = list(page.sections.order_by("order", "id").values_list("pk", flat=True))
        new = [ids[-1]] + ids[:-1]
        r = self.admin_client().post(f"/admin/pages/{page.pk}/reorder-sections/", {"ids": new})
        self.assertEqual(r.json(), {"ok": True})
        self.assertEqual(list(page.sections.order_by("order").values_list("pk", flat=True)), new)
        self.assertTrue(Revision.objects.filter(reason__startswith="Before reordering the sections").exists())
        self.assertEqual(Client().post(f"/admin/pages/{page.pk}/reorder-sections/", {"ids": new}).status_code, 302)


class MediaLibraryTest(SeededTestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        root = Path(self.media)
        (root / "seed").mkdir()
        Image.new("RGB", (40, 30), "purple").save(root / "seed" / "used.jpg")
        Image.new("RGB", (40, 30), "green").save(root / "old.jpg")
        (root / "_v").mkdir()
        Image.new("RGB", (40, 30), "green").save(root / "_v" / "old-480.webp")
        Section.objects.filter(pk=Section.objects.first().pk).update(image_url="/media/seed/used.jpg")

    def png(self, name="new photo.png"):
        buf = io.BytesIO()
        Image.new("RGB", (60, 40), "blue").save(buf, "PNG")
        return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")

    def test_library_shows_usage(self):
        with override_settings(MEDIA_ROOT=self.media):
            html = self.admin_client().get("/admin/media/").content.decode()
        self.assertIn("used.jpg", html)
        self.assertIn("In use · 1", html)
        self.assertIn("old.jpg", html)
        self.assertNotIn("old-480.webp", html.split("ap-media-grid", 1)[1].split("old.jpg")[0])  # copies hidden

    def test_upload_and_delete(self):
        a = self.admin_client()
        with override_settings(MEDIA_ROOT=self.media):
            a.post("/admin/media/upload/", {"files": [self.png()]})
            self.assertTrue((Path(self.media) / "library" / "new_photo.png").exists())
            bad = SimpleUploadedFile("x.svg", b"<svg onload='alert(1)'/>", content_type="image/svg+xml")
            a.post("/admin/media/upload/", {"files": [bad]})
            self.assertFalse((Path(self.media) / "library" / "x.svg").exists())
            fake = SimpleUploadedFile("fake.jpg", b"not a photo", content_type="image/jpeg")
            a.post("/admin/media/upload/", {"files": [fake]})
            self.assertFalse((Path(self.media) / "library" / "fake.jpg").exists())

            a.post("/admin/media/delete/", {"name": "old.jpg"})
            self.assertFalse((Path(self.media) / "old.jpg").exists())
            self.assertFalse((Path(self.media) / "_v" / "old-480.webp").exists())  # its copies too
            a.post("/admin/media/delete/", {"name": "seed/used.jpg"})
            self.assertTrue((Path(self.media) / "seed" / "used.jpg").exists())  # in use: refused
            a.post("/admin/media/delete/", {"name": "../manage.py"})
            a.post("/admin/media/delete/", {"name": "_v/old-480.webp"})
        self.assertTrue(Path("manage.py").exists())

    def test_staff_only(self):
        self.assertEqual(Client().get("/admin/media/").status_code, 302)
        self.assertEqual(Client().post("/admin/media/delete/", {"name": "old.jpg"}).status_code, 302)
