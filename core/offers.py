"""One switch per offer. Services with a code (Content → Services) are "offers": when one is switched off, or a page
is unpublished, every link to it disappears by itself: menu, footer, cards, buttons, quote-form options, the page,
the sitemap and llms.txt. /portfolio/ is hidden the same way until it has a published project.

Sections can be tied to an offer with "Show only when" (Section.show_when): "code" or "!code" (when it is off).
"""

import re
from urllib.parse import parse_qs, urlsplit

from .models import Page, Project, Service, SiteSettings

_TEXT_LINK = re.compile(r"\[([^\]\[]+)\]\(([^\s()]+)\)")


class Hidden:
    """What visitors must not be sent to right now."""

    def __init__(self):
        offers = list(Service.objects.exclude(code=""))
        self.on = {o.code for o in offers if o.is_active}
        self.off = {o.code for o in offers} - self.on
        pages = Page.objects.live()
        self.paths = {p.get_absolute_url() for p in pages.filter(is_active=False)}
        self.paths |= {o.link_url.strip() for o in offers if not o.is_active and o.link_url.startswith("/")}
        if not Project.objects.live().exists():
            self.paths.add("/portfolio/")

    def url(self, url):
        """True when a link points to something hidden."""
        if not (url or "").startswith("/"):
            return False
        parts = urlsplit(url)
        if parts.path in self.paths or (parts.fragment and f"{parts.path}#{parts.fragment}" in self.paths):
            return True
        query = parse_qs(parts.query)
        return any(code in self.off for key in ("service", "engagement") for code in query.get(key, []))

    def text(self, text):
        """Editor text with its links to hidden addresses turned back into plain words."""
        return _TEXT_LINK.sub(lambda m: m[1] if self.url(m[2]) else m[0], text or "")

    def section(self, section):
        rule = section.show_when.strip()
        if not rule:
            return False
        return rule[1:] in self.on if rule.startswith("!") else rule not in self.on

    def prune(self, sections):
        """Drop hidden sections, cards and buttons from a page about to be drawn (in memory only, nothing is saved)."""
        kept = [s for s in sections if not self.section(s)]
        site = SiteSettings.load()
        contact = {"{email}": site.email and f"mailto:{site.email}", "{phone}": site.phone and site.phone_link}
        for s in kept:
            for name in ("button", "button2"):
                url = getattr(s, f"{name}_url")
                if url in contact:  # "{email}" / "{phone}" buttons use Site Settings, and wait until it is filled in
                    setattr(s, f"{name}_url", contact[url])
                if self.url(url) or (url in contact and not contact[url]):
                    setattr(s, f"{name}_label", "")
            for name in ("subtitle", "body", "note"):
                setattr(s, name, self.text(getattr(s, name)))
            if self.url(s.center_url):
                s.center_url = ""
            for item in s.items.all():
                item.text = self.text(item.text)
                if item.link_url and self.url(item.link_url):
                    if item.group == "tags":  # the 3D hero keeps its shape: the tag stays, without a link
                        item.link_url = ""
                    else:
                        item.is_active = False
        return kept
