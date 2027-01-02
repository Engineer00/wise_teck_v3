"""The commercial website (build_commercial, WISETECK-01 V8): pages, offer switches, portfolio, quote form, SEO."""

import json
import re
from io import StringIO

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings

from core.management.commands.build_commercial import PAGES
from core.models import (
    ContactMessage,
    Item,
    NavItem,
    Page,
    Project,
    Redirect,
    Revision,
    Section,
    Service,
    SiteSettings,
)

STAFF = "/staff-augmentation/"
CORE = ["/" if slug == "home" else f"/{slug}/" for slug in PAGES]
HIDDEN_AT_FIRST = {STAFF, "/portfolio/"}


def graph(html):
    block = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1)
    return {node["@type"]: node for node in json.loads(block)["@graph"]}


class CommercialCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", no_download=True, stdout=StringIO(), stderr=StringIO())
        call_command("build_commercial", yes=True, stdout=StringIO())
        cls.staff_offer = Service.objects.get(code="staff-augmentation")
        Service.objects.filter(pk=cls.staff_offer.pk).update(is_active=False)  # most tests check the switched-off site

    def setUp(self):
        cache.clear()

    def html(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)
        return response.content.decode()

    def staff_on(self):
        Service.objects.filter(pk=self.staff_offer.pk).update(is_active=True)

    def project(self, **fields):
        values = {"title": "Sample catalogue", "service": Service.objects.get(code="e-commerce"), "problem": "Mixed."}
        return Project.objects.create(**{**values, "reviewer": "PM", "permission": True, "is_active": True, **fields})


class PagesTest(CommercialCase):
    def test_every_core_page_opens_except_the_two_waiting_for_approval(self):
        self.assertEqual(len(CORE), 14)
        for url in CORE:
            expected = 404 if url in HIDDEN_AT_FIRST else 200
            self.assertEqual(self.client.get(url).status_code, expected, url)

    def test_no_page_links_to_a_missing_page(self):
        self.staff_on()
        self.project()
        for start in CORE + [f"/blog/{s}/" for s in ("ai-automation-reshaping-everyday-it-work",)]:
            for link in set(re.findall(r'href="(/[^"]*)"', self.html(start))):
                path = link.split("#")[0].replace("&amp;", "&")
                if path and not path.startswith(("/static/", "/media/")):
                    self.assertIn(self.client.get(path).status_code, (200,), f"{start} -> {link}")

    def test_anchors_exist(self):
        for url in CORE:
            if url in HIDDEN_AT_FIRST:
                continue
            for target, anchor in set(re.findall(r'href="(/[^"#?]*)?(?:\?[^"#]*)?#([\w-]+)"', self.html(url))):
                self.assertIn(f'id="{anchor}"', self.html(target or url), f"{url} -> {target}#{anchor}")

    def test_old_pages(self):
        self.assertRedirects(self.client.get("/corporate-services/"), "/services/", status_code=301)
        self.assertRedirects(self.client.get("/earning-blocks/"), "/services/", status_code=301)
        for slug in ("wise-college", "student-loan-scheme", "placement"):  # kept until the Village site has them
            self.assertEqual(self.client.get(f"/{slug}/").status_code, 200)
            self.assertNotIn(f'href="/{slug}/"', self.html("/"))

    def test_the_dead_email_address_is_gone(self):
        for url in CORE:
            if url not in HIDDEN_AT_FIRST:
                self.assertNotIn("wise-teck.org", self.html(url), url)

    def test_building_twice_changes_nothing_and_history_is_kept(self):
        before = (Page.objects.count(), Section.objects.count(), Item.objects.count(), NavItem.objects.count())
        call_command("build_commercial", yes=True, stdout=StringIO())
        after = (Page.objects.count(), Section.objects.count(), Item.objects.count(), NavItem.objects.count())
        self.assertEqual(before, after)
        home = Page.objects.get(slug="home")
        self.assertTrue(Revision.objects.filter(object_id=home.pk, content_type__model="page").exists())


class OfferSwitchTest(CommercialCase):
    def test_staffing_and_monthly_packages_are_on_after_a_build(self):
        call_command("build_commercial", yes=True, stdout=StringIO())
        self.assertEqual(self.client.get(STAFF).status_code, 200)
        self.assertIn("Starter / 20 h", self.html("/engagement-models/"))

    def test_hidden_offer_is_mentioned_nowhere(self):
        for url in CORE:
            if url not in HIDDEN_AT_FIRST:
                self.assertNotRegex(self.html(url).lower(), r"staff[\s|-]*augmentation|flexible technical teams", url)
        self.assertNotIn(STAFF, self.html("/sitemap.xml") + self.html("/llms.txt"))

    def test_one_switch_shows_it_everywhere(self):
        self.staff_on()
        self.assertEqual(self.client.get(STAFF).status_code, 200)
        home = self.html("/")
        self.assertIn("staff-augmentation", home)
        self.assertEqual(home.count("<h1"), 1)
        self.assertIn(f'href="{STAFF}"', home)
        self.assertIn('value="staff-augmentation"', self.html("/contact/"))
        self.assertIn(STAFF, self.html("/sitemap.xml"))

    def test_about_shows_the_chief_executive_and_the_team(self):
        """Five photos; the member without one gets the dark placeholder. Nobody else is listed."""
        page = self.html("/about/")
        team = page[page.index('class="blocks team"') :]
        team = team[: team.index("</section>")]
        for name in (
            "Salman Akbar",
            "Wasif Maqsood",
            "Hamid Amin",
            "Muhammad Asif",
            "Hamza Arif",
            "Muhammad Abdul Rehman",
        ):
            self.assertIn(f"<h3>{name}</h3>", team)
        self.assertEqual(team.count("<article"), 6)
        self.assertEqual(team.count("<img"), 5)
        self.assertIn("Led by", page)
        self.assertIn("hamda-tariq", page)
        self.assertEqual(team.count("fa-user"), 1)

    def test_switching_off_a_service_removes_its_page_links_and_option(self):
        Service.objects.filter(code="video-editing").update(is_active=False)
        self.assertEqual(self.client.get("/services/video-editing/").status_code, 404)
        for url in ("/", "/services/", "/about/", "/contact/"):
            self.assertNotIn('href="/services/video-editing/"', self.html(url), url)
        self.assertNotIn('value="video-editing"', self.html("/contact/"))

    def test_unpublished_page_disappears_from_the_menu(self):
        Page.objects.filter(slug="about").update(is_active=False)
        self.assertNotIn('href="/about/"', self.html("/services/"))

    def test_names_are_edited_in_one_place(self):
        Service.objects.filter(code="ai-automation").update(name="Smart Workflows")
        for url in ("/", "/services/", "/contact/"):
            self.assertIn("Smart Workflows", self.html(url))


class PortfolioTest(CommercialCase):
    def test_appears_with_the_first_project(self):
        self.assertNotIn('href="/portfolio/"', self.html("/"))
        project = self.project()
        self.assertIn('href="/portfolio/"', self.html("/"))
        self.assertIn(project.title, self.html("/"))
        page = self.html(project.get_absolute_url())
        self.assertIn("<h2>The Problem</h2>", page)
        self.assertNotIn("<h2>Results</h2>", page)
        self.assertNotIn(project.reviewer + "<", page)
        self.assertIn(project.get_absolute_url(), self.html("/sitemap.xml"))

    def test_filter(self):
        self.project()
        self.project(title="Booking demo", service=Service.objects.get(code="mobile-app"))
        page = self.html("/portfolio/?service=mobile-app")
        self.assertIn("Booking demo", page)
        self.assertNotIn("Sample catalogue", page)
        self.assertIn('<link rel="canonical" href="http://testserver/portfolio/"', page)

    def test_tabs(self):
        """A project with its own tab leaves its service's tab; the home page links to the full list."""
        call_command("build_portfolio", stdout=StringIO())
        page = self.html("/portfolio/?service=mobile-app")
        self.assertEqual(page.count('<article class="blockc work'), 2)
        self.assertIn("Book a Service and Watch It Arrive", page)
        page = self.html("/portfolio/?service=video-editing")
        self.assertEqual(page.count('<article class="blockc work'), 8)
        self.assertIn('href="/portfolio/#work"', self.html("/"))

    def test_ready_made_portfolio(self):
        for _ in range(2):  # the second run adds nothing and keeps edits
            call_command("build_portfolio", stdout=StringIO())
            Project.objects.filter(slug="editing-showreel").update(title="Our Showreel")
        self.assertEqual(Project.objects.live().count(), 25)
        page = self.html("/portfolio/")
        self.assertIn("Our Showreel", page)
        for draft in Project.objects.filter(is_active=False):
            self.assertNotIn(draft.title, page)
            self.assertEqual(self.client.get(draft.get_absolute_url()).status_code, 404)
        for project in Project.objects.live():
            project.full_clean()
            detail = self.html(project.get_absolute_url())
            if project.link_url:
                self.assertIn(f'href="{project.link_url}"', detail)
            quote = f"/contact/?service={project.service.code}#quote" if project.service else "/contact/#quote"
            self.assertIn(quote, detail)

    def test_service_page_shows_only_its_own_projects(self):
        self.assertNotIn("Related Work", self.html("/services/e-commerce/"))
        self.project()
        self.assertIn("Sample catalogue", self.html("/services/e-commerce/"))
        self.assertNotIn("Sample catalogue", self.html("/services/mobile-app/"))

    def test_needs_reviewer_and_permission(self):
        with self.assertRaises(ValidationError):
            Project(title="Unchecked", is_active=True).full_clean()


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class QuoteFormTest(CommercialCase):
    def test_whatsapp_opens_a_chat_with_the_site_number(self):
        html = self.client.get("/contact/").content.decode()
        # top bar, contact card, footer and the phone bar
        self.assertEqual(html.count('href="https://wa.me/923211912662"'), 4)
        self.assertNotIn("{whatsapp}", html)

    DATA = {"name": "Sara", "email": "sara@example.com", "message": "A shop catalogue", "consent": "on"}

    def send(self, **changes):
        return self.client.post("/contact/", {**self.DATA, **changes}, follow=True)

    def test_one_record_reference_alert_and_confirmation(self):
        SiteSettings.objects.update(notify_email="bd@example.com")
        page = self.send(services=["e-commerce", "video-editing"], engagement="monthly")
        lead = ContactMessage.objects.get()
        self.assertRegex(lead.reference, r"^WT-\d{4}-\d{4,}$")
        self.assertContains(page, lead.reference)
        self.assertEqual(lead.services, "E-Commerce & Digital Marketing, Video Editing")
        self.assertEqual(lead.engagement, "Managed Monthly Services")
        self.assertEqual([m.to for m in mail.outbox], [["bd@example.com"], ["sara@example.com"]])
        self.assertIn(lead.reference, mail.outbox[1].body)

    def test_same_brief_twice_is_saved_once(self):
        self.send()
        self.send()
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_refused(self):
        for changes in (
            {"consent": ""},
            {"message": ""},
            {"email": ""},
            {"email": "", "phone": "12"},
            {"services": ["staff-augmentation"]},
            {"engagement": "staff-augmentation"},
            {"website": "spam"},
        ):
            self.assertContains(self.send(**changes), "Brief not sent")
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_phone_alone_is_enough(self):
        self.send(email="", phone="0300 1234567")
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_links_choose_options(self):
        page = self.html("/contact/?service=ai-automation&engagement=project")
        self.assertRegex(page, r'value="ai-automation" checked')
        self.assertRegex(page, r'value="project" selected')

    @override_settings(EMAIL_BACKEND="does.not.Exist")
    def test_failed_alert_is_kept_and_retried(self):
        SiteSettings.objects.update(notify_email="bd@example.com")
        with self.assertLogs("core.views", "ERROR"):
            self.send()
        self.assertTrue(ContactMessage.objects.get().alert_pending)
        with override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"):
            call_command("retry_alerts", stdout=StringIO())
        self.assertFalse(ContactMessage.objects.get().alert_pending)

    def test_enquiry_list_and_export(self):
        self.send(name="=cmd()")
        self.assertEqual(self.client.get("/admin/messages/export/").status_code, 302)
        self.client.force_login(User.objects.create_superuser("boss", "b@example.com", "pw"))
        lead = ContactMessage.objects.get()
        self.assertContains(self.client.get("/admin/messages/"), lead.reference)
        self.assertEqual(self.client.get(f"/admin/messages/{lead.pk}/change/").status_code, 200)
        export = self.client.get("/admin/messages/export/").content.decode()
        self.assertIn("'=cmd()", export)


class SearchTest(CommercialCase):
    def test_titles_and_descriptions_are_unique_and_fit(self):
        pages = Page.objects.filter(slug__in=PAGES)
        self.assertEqual(len({p.title for p in pages}), 14)
        self.assertEqual(len({p.meta_description for p in pages}), 14)
        for p in pages:
            self.assertLessEqual(len(p.title), 60, p.title)
            self.assertLessEqual(len(p.meta_description), 160, p.slug)

    def test_structured_data(self):
        home = graph(self.html("/"))
        self.assertEqual(home["Organization"]["name"], "Wise Teck")
        self.assertNotIn("EducationalOrganization", home)
        self.assertEqual(len(home["FAQPage"]["mainEntity"]), 5)
        self.assertNotIn("](", json.dumps(home["FAQPage"]))
        service = graph(self.html("/services/ai-automation/"))
        self.assertEqual(service["Service"]["serviceType"], "AI Automation")
        self.assertIn("BreadcrumbList", service)

    def test_llms_txt_lists_the_services(self):
        text = self.html("/llms.txt")
        self.assertIn("## Services", text)
        self.assertIn("/services/video-editing/", text)

    def test_redirect_removed_when_the_address_is_a_page_again(self):
        self.assertFalse(Redirect.objects.filter(old_path__in=CORE).exists())


class AdminTest(CommercialCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(User.objects.create_superuser("boss", "b@example.com", "pw"))

    def test_every_new_section_can_be_edited(self):
        for layout in ("offers", "faq", "table", "projects", "quote_form", "home_hero"):
            pk = Section.objects.filter(layout=layout).first().pk
            self.assertEqual(self.client.get(f"/admin/sections/{pk}/change/").status_code, 200, layout)
        for name in ("services", "portfolio", "messages"):
            self.assertEqual(self.client.get(f"/admin/{name}/").status_code, 200, name)
        self.assertEqual(self.client.get("/admin/portfolio/add/").status_code, 200)

    def test_hidden_pages_can_be_previewed(self):
        for slug in ("staff-augmentation", "portfolio"):
            pk = Page.objects.get(slug=slug).pk
            self.assertEqual(self.client.get(f"/preview/page/{pk}/").status_code, 200)

    def test_nested_address_can_be_saved(self):
        page = Page.objects.get(slug="services/video-editing")
        data = {"title": page.title, "slug": page.slug, "meta_description": "Changed.", "is_active": "on"}
        self.assertEqual(self.client.post(f"/admin/pages/{page.pk}/change/", data).status_code, 302)
        page.refresh_from_db()
        self.assertEqual(page.meta_description, "Changed.")
