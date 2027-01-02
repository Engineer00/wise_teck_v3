import time

from django.conf import settings
from django.db.models import Prefetch

from . import theme
from .models import FooterColumn, FooterLink, NavItem, Program, SiteSettings
from .offers import Hidden

ASSET_V = time.strftime("%Y%m%d%H%M%S")  # cache-buster: browsers re-fetch CSS/JS after each deploy / restart


def site(request):
    if request.path.startswith("/admin"):
        site_settings = SiteSettings.load()
        return {
            "site": site_settings,
            "site_logo": site_settings.logo_src,
            "asset_v": ASSET_V,  # admin panel
            "theme": None,
            "theme_css": "",
            "theme_map": "",
            "theme_preview": "",
        }
    hidden = getattr(request, "hidden_links", None) or Hidden()
    menu = NavItem.objects.filter(is_active=True)
    menu = menu.exclude(pk__in=[n.pk for n in menu if hidden.url(n.url)])
    links = FooterLink.objects.all()
    links = links.exclude(pk__in=[n.pk for n in links if hidden.url(n.url)])
    site_settings = SiteSettings.load()
    scheme, preview_name = _scheme(request, site_settings)
    request.uses_analytics = bool(site_settings.ga_id)  # AnalyticsCSPMiddleware allows Google's scripts on these pages
    return {
        "site": site_settings,
        "theme": scheme,
        "theme_css": theme.css_overrides(scheme),
        "theme_map": theme.js_map(scheme),
        "theme_preview": preview_name,
        "nav": menu.filter(parent__isnull=True).prefetch_related(Prefetch("children", queryset=menu)),
        "footer_columns": FooterColumn.objects.prefetch_related(Prefetch("links", queryset=links)),
        "programs": [p for p in Program.objects.filter(is_active=True) if not hidden.url(p.link_url)],
        "asset_v": ASSET_V,
        "can_edit": can_edit(request),
    }


def can_edit(request):
    """Signed-in staff see an Edit button on every section. Visitors without a sign-in cookie are never looked up."""
    if settings.SESSION_COOKIE_NAME not in request.COOKIES:
        return False
    user = getattr(request, "user", None)
    return bool(user and user.is_authenticated and user.is_staff)


class _Preview:
    """Unsaved custom colours from the admin's Preview button."""

    def __init__(self, query):
        self.color_scheme = theme.CUSTOM
        self.color_primary, self.color_accent, self.color_dark = (
            query.get(k, "") for k in ("primary", "accent", "dark")
        )


def _scheme(request, site_settings):
    """(active scheme or None, name of a previewed scheme or "")."""
    key = request.GET.get("scheme")
    if key is None or not (request.user.is_authenticated and request.user.is_staff):
        return theme.resolve(site_settings), ""
    source = _Preview(request.GET) if key == theme.CUSTOM else site_settings
    name = dict(theme.CHOICES).get(key, "")
    return theme.resolve(source, preview=key), name
