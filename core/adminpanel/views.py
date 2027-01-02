"""
Wise-Teck admin panel — full CRUD for all site models.

Ported from the original site's custom panel (same screens and styling) and extended with the
v2 website structure: pages, sections with their cards, menu, footer and site settings.
"""

import csv
from datetime import datetime
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from .. import lighthouse, seo_audit, stats, throttle, trial, versioning
from ..layouts import ALWAYS, GUIDE
from ..models import (
    BlogPost,
    ContactMessage,
    Course,
    FooterColumn,
    NavItem,
    Page,
    Program,
    Project,
    Redirect,
    Revision,
    Section,
    Service,
    SiteSettings,
    SuccessStory,
    TeamMember,
)
from ..permissions import DEMO_NOTICE, is_demo, staff_required
from ..seo import base_url
from . import forms as F

YES_NO = [(True, "Yes"), (False, "No")]
LIVE_OR_DRAFT = [(True, "Live pages"), (False, "Drafts")]


def page_choices():
    return [(p.pk, str(p)) for p in Page.objects.all()]


# ---------------------------------------------------------------------------
# Resource registry — mirrors Django admin list/search/filter capabilities
# ---------------------------------------------------------------------------

RESOURCES = {
    # --- Website -----------------------------------------------------------
    "pages": {
        "group": "Website",
        "model": Page,
        "form": F.PageForm,
        "label": "Pages",
        "singular": "Page",
        "icon": "file",
        "list_fields": [
            ("__str__", "Title"),
            ("address", "Address"),
            ("section_count", "Sections"),
            ("status", "Status"),
        ],
        "search_fields": ["title", "slug", "meta_description"],
        "filter_fields": [
            ("draft_of__isnull", "Type", LIVE_OR_DRAFT),
            ("is_active", "Published", YES_NO),
            ("noindex", "Hidden from search", YES_NO),
        ],
        "children": "sections",
        "fieldsets": [
            ("Page", ["title", "slug", "meta_description", "is_active", "publish_at"]),
            ("Link previews (WhatsApp, Facebook, LinkedIn, X)", ["share_title", "share_description", "share_image"]),
            ("Search engines (advanced)", ["noindex", "canonical_url"]),
        ],
    },
    "sections": {
        "group": "Website",
        "model": Section,
        "form": F.SectionForm,
        "formsets": [
            {
                "key": "items",
                "class": F.ItemFormSet,
                "label": "Cards / items in this section",
                "add_help": "Fill in the empty card to add one. Save to get another empty card.",
            },
            {
                "key": "details",
                "class": F.DetailFormSet,
                "label": "Extra details (label + value)",
                "add_help": "Fill in an empty row to add a detail: a label (e.g. Fee) and its value (e.g. Rs 15,000; "
                "**double stars** = bold). Lower order numbers come first. Save to get more empty rows.",
            },
        ],
        "label": "Sections",
        "singular": "Section",
        "icon": "layers",
        "list_fields": [
            ("page", "Page"),
            ("order", "Order"),
            ("layout", "Layout"),
            ("title", "Title"),
            ("is_active", "Show"),
        ],
        "search_fields": ["title", "eyebrow", "subtitle", "body", "page__title"],
        "filter_fields": [
            ("page", "Page", page_choices),
            ("layout", "Layout", Section.LAYOUTS),
            ("is_active", "Show", YES_NO),
        ],
        "fieldsets": [
            (
                "Placement",
                ["page", "order", "layout", "is_active", "show_when", "anchor", "spacing", "divider_after", "motif"],
            ),
            ("Heading", ["crumbs", "eyebrow", "title", "highlight", "lined", "subtitle"]),
            ("Text", ["body", "note", "list_title", "list_items"]),
            (
                "Buttons",
                [
                    "button_label",
                    "button_url",
                    "button_style",
                    "button_icon",
                    "button2_label",
                    "button2_url",
                    "button2_style",
                    "button2_icon",
                ],
            ),
            (
                "Visual",
                [
                    "visual",
                    "image",
                    "image_url",
                    "image_alt",
                    "image2",
                    "image2_url",
                    "image_side",
                    "badge_icon",
                    "badge_text",
                    "stats_style",
                ],
            ),
            ("Quote", ["quote_text", "quote_highlight", "quote_author", "quote_role", "quote_icon"]),
            ("Centre label / pill", ["center_small", "center_big", "center_url"]),
            ("Cards", ["columns", "numbered", "item_label", "sub_title", "item_group", "feed_limit"]),
            ("Contact form", ["form_title", "form_fields"]),
        ],
        "prefill": ["page"],
    },
    "menu": {
        "group": "Website",
        "model": NavItem,
        "form": F.NavItemForm,
        "label": "Menu",
        "singular": "Menu Link",
        "icon": "menu",
        "list_fields": [("__str__", "Link"), ("url", "Goes to"), ("order", "Order"), ("is_active", "Show")],
        "search_fields": ["label", "url"],
        "filter_fields": [("is_active", "Show", YES_NO)],
        "ordering": ["parent__order", "parent_id", "order", "id"],
    },
    "programs": {
        "group": "Website",
        "model": Program,
        "sortable": "order",
        "form": F.ProgramForm,
        "label": "Programs",
        "singular": "Program",
        "icon": "cap",
        "list_fields": [("title", "Program"), ("link_url", "Page"), ("order", "Order"), ("is_active", "Show")],
        "search_fields": ["title", "text"],
        "filter_fields": [("is_active", "Show", YES_NO)],
    },
    "footer": {
        "group": "Website",
        "model": FooterColumn,
        "sortable": "order",
        "form": F.FooterColumnForm,
        "formsets": [
            {
                "key": "links",
                "class": F.FooterLinkFormSet,
                "label": "Links in this column",
                "add_help": "Fill in an empty row to add a link. Save to get more empty rows.",
            }
        ],
        "label": "Footer",
        "singular": "Footer Column",
        "icon": "columns",
        "list_fields": [("title", "Column"), ("link_count", "Links"), ("order", "Order")],
        "search_fields": ["title", "links__label"],
        "filter_fields": [],
    },
    "site-settings": {
        "group": "Website",
        "model": SiteSettings,
        "form": F.SiteSettingsForm,
        "label": "Site Settings",
        "singular": "Site Settings",
        "icon": "settings",
        "singleton": True,
        "fieldsets": [
            ("Logo", ["site_name", "logo", "favicon"]),
            ("Colour scheme", ["color_scheme", "color_primary", "color_accent", "color_dark"]),
            ("Announcement bar", ["announcement", "announcement_label", "announcement_url"]),
            ("Top bar and contact", ["topbar_text", "phone", "email", "address", "registration"]),
            ("Header button", ["apply_label", "apply_url"]),
            ("Footer", ["footer_text", "footer_contact_title", "copyright"]),
            ("Social links", ["facebook", "instagram", "linkedin", "youtube", "upwork", "fiverr"]),
            ("Contact form", ["notify_email", "contact_success", "contact_error", "ack_subject", "ack_body"]),
            ("Page not found (404)", ["notfound_title", "notfound_highlight", "notfound_text", "notfound_button"]),
            (
                "Search engines and statistics",
                [
                    "seo_name",
                    "org_type",
                    "site_url",
                    "meta_description",
                    "seo_suffix",
                    "share_image",
                    "city",
                    "country_code",
                    "google_verification",
                    "bing_verification",
                    "ga_id",
                    "trend_keywords",
                    "robots_extra",
                ],
            ),
            ("3D coin colours (optional)", ["coin_base_color", "coin_ring_color", "coin_ring2_color"]),
        ],
    },
    "redirects": {
        "group": "Website",
        "model": Redirect,
        "form": F.RedirectForm,
        "label": "Redirects",
        "singular": "Redirect",
        "icon": "redirect",
        "list_fields": [
            ("old_path", "Old address"),
            ("new_path", "New address"),
            ("permanent", "Permanent"),
            ("hits", "Visits"),
            ("is_active", "Active"),
        ],
        "search_fields": ["old_path", "new_path"],
        "filter_fields": [("is_active", "Active", YES_NO)],
    },
    # --- Content (from the original site) ------------------------------------
    "success-stories": {
        "group": "Content",
        "model": SuccessStory,
        "sortable": "display_order",
        "form": F.SuccessStoryForm,
        "label": "Success Stories",
        "singular": "Success Story",
        "icon": "trophy",
        "list_fields": [
            ("title", "Title"),
            ("client_name", "Student"),
            ("category", "Category"),
            ("is_featured", "Featured"),
            ("is_active", "Published"),
            ("publish_at", "Go live at"),
        ],
        "search_fields": ["title", "client_name", "short_description", "category"],
        "filter_fields": [("is_active", "Published", YES_NO), ("is_featured", "Featured", YES_NO)],
    },
    "team": {
        "group": "Content",
        "model": TeamMember,
        "sortable": "display_order",
        "form": F.TeamMemberForm,
        "label": "Team",
        "singular": "Team Member",
        "icon": "users",
        "list_fields": [
            ("name", "Name"),
            ("designation", "Designation"),
            ("service", "Department"),
            ("display_order", "Order"),
            ("is_active", "Show"),
        ],
        "search_fields": ["name", "designation", "short_description", "service"],
        "filter_fields": [("is_active", "Show", YES_NO)],
    },
    "blogs": {
        "group": "Content",
        "model": BlogPost,
        "form": F.BlogPostForm,
        "label": "Blogs",
        "singular": "Blog Post",
        "icon": "book",
        "list_fields": [
            ("title", "Title"),
            ("author", "Author"),
            ("category", "Category"),
            ("is_featured", "Featured"),
            ("is_active", "Published"),
            ("publish_at", "Go live at"),
            ("published_at", "Date shown"),
        ],
        "search_fields": ["title", "short_description", "content", "author", "category"],
        "filter_fields": [("is_active", "Published", YES_NO), ("is_featured", "Featured", YES_NO)],
    },
    "services": {
        "group": "Content",
        "model": Service,
        "sortable": "display_order",
        "form": F.ServiceForm,
        "label": "Services",
        "singular": "Service",
        "icon": "briefcase",
        "list_fields": [
            ("name", "Name"),
            ("kind", "Type"),
            ("code", "Offer code"),
            ("display_order", "Order"),
            ("is_active", "Show"),
        ],
        "search_fields": ["name", "short_description", "code"],
        "filter_fields": [("is_active", "Show", YES_NO), ("kind", "Type", Service.KINDS)],
    },
    "portfolio": {
        "group": "Content",
        "model": Project,
        "sortable": "display_order",
        "form": F.ProjectForm,
        "label": "Portfolio",
        "singular": "Project",
        "icon": "layers",
        "list_fields": [
            ("title", "Project"),
            ("kind", "Type"),
            ("service", "Service"),
            ("permission", "Permission"),
            ("is_active", "Published"),
        ],
        "search_fields": ["title", "short_description"],
        "filter_fields": [("is_active", "Published", YES_NO), ("kind", "Type", Project.KINDS)],
        "fieldsets": [
            ("Card", ["title", "slug", "kind", "service", "tab", "short_description", "image", "image_alt"]),
            (
                "Case details (empty ones are not shown)",
                ["problem", "scope", "approach", "tools", "contribution", "output", "results", "limitations"],
            ),
            ("Link and date", ["link_label", "link_url", "completed_on"]),
            ("Approval and publishing", ["reviewer", "permission", "is_active", "publish_at", "display_order"]),
        ],
    },
    "courses": {
        "group": "Content",
        "model": Course,
        "sortable": "display_order",
        "form": F.CourseForm,
        "label": "Courses",
        "singular": "Course",
        "icon": "calendar",
        "list_fields": [
            ("name", "Course"),
            ("fee", "Fee"),
            ("start_date", "Next start"),
            ("display_order", "Order"),
            ("is_active", "Show"),
        ],
        "search_fields": ["name", "short_description", "schedule"],
        "filter_fields": [("is_active", "Show", YES_NO)],
    },
    # --- Inbox -----------------------------------------------------------------
    "messages": {
        "group": "Inbox",
        "model": ContactMessage,
        "form": F.ContactMessageForm,
        "label": "Enquiries",
        "singular": "Enquiry",
        "icon": "mail",
        "can_add": False,
        "no_history": True,
        "list_fields": [
            ("reference", "Reference"),
            ("name", "Name"),
            ("wants", "Wants"),
            ("status", "Status"),
            ("owner", "Owner"),
            ("due", "Due"),
            ("is_read", "Read"),
            ("created_at", "Received"),
        ],
        "search_fields": ["reference", "name", "organisation", "email", "message", "phone", "interest", "services"],
        "filter_fields": [("status", "Status", ContactMessage.STATUSES), ("is_read", "Read", YES_NO)],
        "fieldsets": [
            ("Follow-up", ["status", "owner", "next_action", "due_date", "internal_notes", "is_read"]),
            ("Contact", ["name", "organisation", "email", "phone", "reply_by"]),
            ("Enquiry", ["services", "engagement", "interest", "message", "timing", "budget"]),
            ("Where it came from", ["page", "source"]),
        ],
    },
}


# Hidden from demo accounts: contact-form messages hold real visitors' names, emails and phone numbers.
PRIVATE_RESOURCES = {"messages"}


def get_resource(slug, user=None):
    resource = RESOURCES.get(slug)
    if not resource or (slug in PRIVATE_RESOURCES and user is not None and is_demo(user)):
        raise Http404("Unknown resource")
    return resource


def resource_url(slug):
    meta = RESOURCES[slug]
    if meta.get("singleton"):
        return reverse("adminpanel_change", kwargs={"resource": slug, "pk": SiteSettings.load().pk})
    return reverse("adminpanel_list", kwargs={"resource": slug})


def nav_items(active=None, user=None):
    demo = user is not None and is_demo(user)
    items = [
        {
            "key": "dashboard",
            "label": "Dashboard",
            "icon": "home",
            "url": reverse("adminpanel_dashboard"),
            "active": active == "dashboard",
        }
    ]
    group = None
    for slug, meta in RESOURCES.items():
        if demo and slug in PRIVATE_RESOURCES:
            continue
        if meta["group"] != group:
            group = meta["group"]
            items.append({"heading": group})
        item = {
            "key": slug,
            "label": meta["label"],
            "icon": meta["icon"],
            "url": resource_url(slug),
            "active": active == slug,
        }
        if not meta.get("singleton"):
            item["count"] = (
                ContactMessage.objects.filter(is_read=False).count()
                if slug == "messages"
                else meta["model"].objects.count()
            )
        items.append(item)
        if slug == "courses":  # the media library is not a model, but belongs with the content screens
            items.append(
                {
                    "key": "media",
                    "label": "Media Library",
                    "icon": "image",
                    "url": reverse("adminpanel_media"),
                    "active": active == "media",
                }
            )
    return items


def format_cell(obj, field_name):
    if field_name == "__str__":
        return {"type": "text", "value": str(obj)}
    if field_name == "status" and isinstance(obj, Page):
        if obj.is_draft:
            when = f" · goes live {timezone.localtime(obj.publish_at):%b %d, %H:%M}" if obj.publish_at else ""
            return {"type": "text", "value": f"Draft of “{obj.draft_of.title}”{when}"}
        return {"type": "text", "value": "Live" if obj.is_active else "Unpublished"}
    if field_name == "address" and isinstance(obj, Page):
        return {"type": "text", "value": "—" if obj.is_draft else obj.get_absolute_url()}
    if field_name == "section_count":
        return {"type": "text", "value": obj.sections.count()}
    if field_name == "wants":
        return {
            "type": "text",
            "value": " · ".join(x for x in (obj.services, obj.engagement, obj.interest) if x) or "—",
        }
    if field_name == "due":
        text = f"{obj.due_date:%b %d, %Y}" if obj.due_date else "—"
        return {"type": "text", "value": f"{text} (overdue)" if obj.is_overdue else text}
    if field_name == "link_count":
        return {"type": "text", "value": obj.links.count()}
    display = getattr(obj, f"get_{field_name}_display", None)
    value = display() if callable(display) else getattr(obj, field_name, None)
    if isinstance(value, bool):
        return {"type": "bool", "value": value}
    if hasattr(value, "strftime"):
        return {
            "type": "text",
            "value": value.strftime("%b %d, %Y %H:%M" if isinstance(value, datetime) else "%b %d, %Y"),
        }
    return {"type": "text", "value": value if value not in (None, "") else "—"}


def form_groups(meta, form):
    """Fields grouped under headings (fieldsets), or one untitled group."""
    if not meta.get("fieldsets"):
        return [(None, list(form))]
    return [(title, [form[n] for n in names if n in form.fields]) for title, names in meta["fieldsets"]]


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


class AdminLoginView(View):
    template_name = "adminpanel/login.html"

    def get(self, request):
        if request.user.is_authenticated and request.user.is_staff:
            return redirect("adminpanel_dashboard")
        return render(request, self.template_name, {"next": request.GET.get("next", "")})

    def post(self, request):
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        next_url = request.POST.get("next") or ""
        if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            next_url = ""
        context = {"username": username, "next": next_url}
        if throttle.blocked("login", request):  # password guessing: wait before trying again
            context["error"] = f"Too many attempts. Please wait {throttle.minutes('login')} minutes and try again."
            return render(request, self.template_name, context, status=429)
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            throttle.clear("login", request)
            login(request, user)
            if is_demo(user) and not trial.enabled():  # with private trials, core/trial.py says what applies
                messages.info(request, DEMO_NOTICE)
            return redirect(next_url or reverse("adminpanel_dashboard"))
        throttle.hit("login", request)
        context["error"] = "Invalid credentials or insufficient permissions."
        return render(request, self.template_name, context)


@staff_required
def admin_logout(request):
    logout(request)
    return redirect("adminpanel_login")


@staff_required
def account_password(request):
    """Change your own password from the panel (Django's form: current password + the password rules in settings)."""
    form = PasswordChangeForm(request.user, request.POST or None)
    for field in form.fields.values():
        field.widget.attrs["class"] = "ap-input"
    form.fields["old_password"].widget.attrs.pop("autofocus", None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)  # stay signed in on this device
        messages.success(request, "Password changed. Use the new password the next time you sign in.")
        return redirect("adminpanel_password")
    return render(
        request,
        "adminpanel/password.html",
        {"form": form, "page_title": "Change password", "nav_items": nav_items("password")},
    )


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------


# Summary cards on the dashboard: what an editor acts on. Everything else has its count in the sidebar.
DASHBOARD_CARDS = {
    "messages": "Enquiries",
    "pages": "Pages",
    "blogs": "Blogs",
    "success-stories": "Stories",
    "team": "Team",
    "services": "Services",
}


def _google_tools(site, base):
    """Links to the Google tools that matter for this site, filled in with its address and keywords."""
    keywords = [k.strip() for k in site.trend_keywords.split(",") if k.strip()][:5]
    geo = (site.country_code or "").upper()
    home = quote(base + "/", safe="")
    return {
        "sitemap": f"{base}/sitemap.xml",
        "search_console": f"https://search.google.com/search-console?resource_id={home}",
        "analytics": "https://analytics.google.com/analytics/web/" if site.ga_id else "",
        "trends": (
            f"https://trends.google.com/trends/explore?date=today%2012-m&geo={geo}&q="
            + ",".join(quote(k) for k in keywords)
        )
        if keywords
        else "",
        "searches": [(k, f"https://www.google.com/search?q={quote(k)}&gl={geo.lower()}") for k in keywords],
        "pagespeed": f"https://pagespeed.web.dev/analysis?url={home}",
        "rich_results": f"https://search.google.com/test/rich-results?url={home}",
        "business": "https://business.google.com/",
        "bing": "https://www.bing.com/webmasters/",
    }


@staff_required
def dashboard(request):
    site = SiteSettings.load()
    demo = is_demo(request.user)
    cards = []
    for slug in DASHBOARD_CARDS:
        if demo and slug in PRIVATE_RESOURCES:
            continue
        meta = RESOURCES[slug]
        model = meta["model"]
        extra = {}
        if slug == "messages":
            extra["unread"] = model.objects.filter(is_read=False).count()
        elif any(f.name == "is_active" for f in model._meta.fields):
            extra["active"] = model.objects.filter(is_active=True).count()
        cards.append(
            {
                "slug": slug,
                "label": DASHBOARD_CARDS[slug],
                "icon": meta["icon"],
                "total": model.objects.count(),
                "extra": extra,
                "url": resource_url(slug),
            }
        )

    return render(
        request,
        "adminpanel/dashboard.html",
        {
            "nav_items": nav_items("dashboard", request.user),
            "page_title": "Dashboard",
            "stats": cards,
            "visitors": stats.summary(),
            "seo": seo_audit.audit(),
            "lighthouse": lighthouse.summary(),
            "google": _google_tools(site, base_url(request, site)),
            "ga_id": site.ga_id,
            "demo": demo,
            "recent_contacts": [] if demo else ContactMessage.objects.all()[:6],
            "recent_blogs": BlogPost.objects.all()[:5],
            "settings_url": resource_url("site-settings"),
            "drafts": Page.objects.drafts().select_related("draft_of").order_by("publish_at", "-updated_at")[:8],
            "scheduled_items": (
                list(BlogPost.objects.filter(is_active=True, publish_at__gt=timezone.now()))
                + list(SuccessStory.objects.filter(is_active=True, publish_at__gt=timezone.now()))
            ),
            "recent_changes": Revision.objects.select_related("user")[:8],
        },
    )


# ---------------------------------------------------------------------------
# Generic CRUD
# ---------------------------------------------------------------------------


@staff_required
def resource_list(request, resource):
    meta = get_resource(resource, request.user)
    if meta.get("singleton"):
        return redirect(resource_url(resource))
    qs = meta["model"].objects.all()
    if meta.get("ordering"):
        qs = qs.order_by(*meta["ordering"])

    q = request.GET.get("q", "").strip()
    if q and meta["search_fields"]:
        query = Q()
        for field in meta["search_fields"]:
            query |= Q(**{f"{field}__icontains": q})
        qs = qs.filter(query).distinct()

    active_filters = {}
    filters = []
    for field_name, label, choices in meta.get("filter_fields", []):
        choices = choices() if callable(choices) else choices
        raw = request.GET.get(field_name, "")
        valid = {str(v) for v, _ in choices}
        if raw in valid:
            value = (
                {"True": True, "False": False}.get(raw, raw) if all(isinstance(v, bool) for v, _ in choices) else raw
            )
            qs = qs.filter(**{field_name: value})
            active_filters[field_name] = raw
        filters.append(
            {
                "name": field_name,
                "label": label,
                "options": [{"value": str(v), "text": t, "selected": raw == str(v)} for v, t in choices],
                "current": active_filters.get(field_name),
            }
        )

    paginator = Paginator(qs, 25)
    page = paginator.get_page(request.GET.get("p"))  # "page" is the Sections filter
    rows = [
        {"obj": obj, "cells": [dict(format_cell(obj, name), name=name) for name, _ in meta["list_fields"]]}
        for obj in page
    ]
    # Drag-and-drop ordering only on the whole, unfiltered list (otherwise the new order would be ambiguous)
    sortable = bool(meta.get("sortable"))
    can_sort = sortable and not q and not active_filters and not page.has_other_pages()

    return render(
        request,
        "adminpanel/list.html",
        {
            "nav_items": nav_items(resource, request.user),
            "page_title": meta["label"],
            "resource": resource,
            "meta": meta,
            "rows": rows,
            "page_obj": page,
            "q": q,
            "active_filters": active_filters,
            "filters": filters,
            "total_count": paginator.count,
            "can_add": meta.get("can_add", True),
            "bulk_actions": bulk_actions(resource, meta),
            "sortable": sortable,
            "can_sort": can_sort,
        },
    )


# ---------------------------------------------------------------------------
# Bulk actions and drag-and-drop ordering
# ---------------------------------------------------------------------------


def bulk_actions(resource, meta):
    """The actions offered for ticked rows of a list: show / hide (or read / unread for messages), and delete.
    Pages are deleted one at a time only (their own confirm screen), because a page takes its sections with it."""
    names = {f.name for f in meta["model"]._meta.fields}
    actions = []
    if resource == "messages":
        actions += [("read", "Mark as read"), ("unread", "Mark as unread")]
    elif "is_active" in names:
        actions += [("show", "Show on the website"), ("hide", "Hide from the website")]
    if resource != "pages":
        actions.append(("delete", "Delete"))
    return actions


def _safe_back(request, fallback):
    back = request.POST.get("back") or ""
    return back if url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}) else fallback


@staff_required
def resource_bulk(request, resource):
    meta = get_resource(resource)
    back = _safe_back(request, reverse("adminpanel_list", kwargs={"resource": resource}))
    if request.method != "POST" or meta.get("singleton"):
        return redirect(back)
    allowed = dict(bulk_actions(resource, meta))
    action = request.POST.get("action", "")
    ids = [int(i) for i in request.POST.getlist("ids") if i.isdigit()]
    objs = list(meta["model"].objects.filter(pk__in=ids))
    if action not in allowed or not objs:
        messages.error(request, "Tick at least one row and choose an action.")
        return redirect(back)
    singular = meta["singular"].lower()
    changed = 0
    with transaction.atomic():
        for obj in objs:
            label = str(obj)
            if action == "delete":
                skip = meta.get("no_history") or (isinstance(obj, Page) and obj.is_draft)
                tracker = (
                    None
                    if skip
                    else versioning.Tracker(obj, f"Before deleting {singular} “{label}”"[:120], _who(request))
                )
                obj.delete()
            elif action in ("read", "unread"):
                tracker = None
                obj.is_read = action == "read"
                obj.save(update_fields=["is_read"])
            else:
                target = action == "show"
                if obj.is_active == target:
                    continue
                verb = "showing" if target else "hiding"
                tracker = (
                    None
                    if meta.get("no_history")
                    else versioning.Tracker(obj, f"Before {verb} {singular} “{label}”"[:120], _who(request))
                )
                obj.is_active = target
                obj.save()
            if tracker:
                tracker.done()
            changed += 1
    done = {
        "delete": "deleted",
        "read": "marked as read",
        "unread": "marked as unread",
        "show": "now shown",
        "hide": "now hidden",
    }
    noun = meta["singular"].lower() if changed == 1 else meta["label"].lower()
    messages.success(request, f"{changed} {noun} {done[action]}." if changed else "Nothing to change.")
    return redirect(back)


def _apply_order(model, field, ids):
    """Number the rows 10, 20, 30… in the given order (gaps leave room for typing an order by hand)."""
    objs = {o.pk: o for o in model.objects.filter(pk__in=ids)}
    ordered = [objs[i] for i in ids if i in objs]
    for n, obj in enumerate(ordered, 1):
        setattr(obj, field, n * 10)
    model.objects.bulk_update(ordered, [field])
    return len(ordered)


def _posted_ids(request):
    return [int(i) for i in request.POST.getlist("ids") if i.isdigit()]


@staff_required
def resource_reorder(request, resource):
    meta = get_resource(resource)
    field = meta.get("sortable")
    if request.method != "POST" or not field:
        return JsonResponse({"ok": False}, status=400)
    ids = _posted_ids(request)
    if set(ids) != set(meta["model"].objects.values_list("pk", flat=True)):
        return JsonResponse({"ok": False, "error": "The list changed. Reload the page and try again."}, status=409)
    _apply_order(meta["model"], field, ids)
    return JsonResponse({"ok": True})


@staff_required
def page_reorder_sections(request, pk):
    page = get_object_or_404(Page, pk=pk)
    if request.method != "POST":
        return JsonResponse({"ok": False}, status=400)
    ids = _posted_ids(request)
    if set(ids) != set(page.sections.values_list("pk", flat=True)):
        return JsonResponse({"ok": False, "error": "The sections changed. Reload the page and try again."}, status=409)
    tracker = versioning.Tracker(page, f"Before reordering the sections of “{page.title}”"[:120], _who(request))
    with transaction.atomic():
        _apply_order(Section, "order", ids)
        tracker.done()
    return JsonResponse({"ok": True})


def _render_form(request, resource, meta, form, formsets, obj):
    is_create = obj is None
    children = None
    if obj is not None and meta.get("children") == "sections":
        children = obj.sections.order_by("order", "id")
    tracked = obj is not None and not meta.get("no_history")
    root = versioning.history_root(obj) if tracked else None
    return render(
        request,
        "adminpanel/form.html",
        {
            "nav_items": nav_items(resource, request.user),
            "page_title": (
                f"Add {meta['singular']}"
                if is_create
                else meta["singular"]
                if meta.get("singleton")
                else f"Edit {meta['singular']}"
            ),
            "resource": resource,
            "meta": meta,
            "form": form,
            "groups": form_groups(meta, form),
            "formsets": formsets,
            "object": obj,
            "is_create": is_create,
            "children": children,
            "view_url": obj.get_absolute_url() if obj is not None and hasattr(obj, "get_absolute_url") else "",
            "back_url": (
                reverse("adminpanel_change", kwargs={"resource": "pages", "pk": obj.page_id})
                if isinstance(obj, Section)
                else ""
            ),
            "layout_guide": {"always": ALWAYS, "layouts": GUIDE} if resource == "sections" else None,
            # drafts, scheduling and version history
            "history": list(versioning.history(root)[:30]) if root is not None else None,
            "history_root": root,
            "history_is_page": isinstance(root, Page),
            "drafts": list(obj.drafts.all()) if isinstance(obj, Page) and not obj.is_draft else [],
            "page_url": (
                reverse("adminpanel_change", kwargs={"resource": "pages", "pk": root.pk})
                if isinstance(root, Page) and not isinstance(obj, Page)
                else ""
            ),
        },
    )


def _who(request):
    return request.user if request.user.is_authenticated else None


def _page_back(request):
    """The page an Edit button was pressed on (?back=/about/#edit-12), if it is on this site."""
    back = request.GET.get("back", "")
    same_site = url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()})
    return back if same_site and back.startswith("/") else ""


def _save(request, resource, meta, obj=None):
    request.page_back = _page_back(request)
    form = meta["form"](
        request.POST or None,
        request.FILES or None,
        instance=obj,
        initial={k: request.GET[k] for k in meta.get("prefill", []) if k in request.GET} if obj is None else None,
    )
    formsets = [
        dict(spec, formset=spec["class"](request.POST or None, request.FILES or None, instance=obj or meta["model"]()))
        for spec in meta.get("formsets", [])
    ]
    valid = [form.is_valid()] + [fs["formset"].is_valid() for fs in formsets]  # check them all, to show every error
    if request.method == "POST" and all(valid):
        target = obj if obj is not None else (form.cleaned_data.get("page") if resource == "sections" else None)
        label = f"{meta['singular'].lower()} “{obj}”" if obj is not None else f"new {meta['singular'].lower()}"
        tracker = (
            None
            if meta.get("no_history")
            else versioning.Tracker(target, f"Before editing {label}"[:120], _who(request))
        )
        with transaction.atomic():
            saved = form.save()
            for fs in formsets:
                fs["formset"].instance = saved
                fs["formset"].save()
            if tracker:
                tracker.done()
        if request.page_back and obj is not None:
            return redirect(request.page_back)
        verb = "created" if obj is None else "updated"
        messages.success(request, f"{meta['singular']} {verb} successfully.")
        return redirect("adminpanel_change", resource=resource, pk=saved.pk)
    return _render_form(request, resource, meta, form, formsets, obj)


@staff_required
def resource_create(request, resource):
    meta = get_resource(resource, request.user)
    if meta.get("singleton") or not meta.get("can_add", True):
        return redirect(resource_url(resource))
    return _save(request, resource, meta)


@staff_required
def resource_change(request, resource, pk):
    meta = get_resource(resource, request.user)
    obj = get_object_or_404(meta["model"], pk=pk)
    return _save(request, resource, meta, obj)


@staff_required
def resource_delete(request, resource, pk):
    meta = get_resource(resource, request.user)
    if meta.get("singleton"):
        return redirect(resource_url(resource))
    obj = get_object_or_404(meta["model"], pk=pk)
    if request.method == "POST":
        label = str(obj)
        back = (
            reverse("adminpanel_change", kwargs={"resource": "pages", "pk": obj.page_id})
            if isinstance(obj, Section)
            else reverse("adminpanel_list", kwargs={"resource": resource})
        )
        if isinstance(obj, Page) and obj.is_draft:
            back = reverse("adminpanel_change", kwargs={"resource": "pages", "pk": obj.draft_of_id})
        skip = meta.get("no_history") or (isinstance(obj, Page) and obj.is_draft)  # discarding a draft
        tracker = (
            None
            if skip
            else versioning.Tracker(obj, f"Before deleting {meta['singular'].lower()} “{label}”"[:120], _who(request))
        )
        with transaction.atomic():
            obj.delete()
            if tracker:
                tracker.done()
        messages.success(request, f"{meta['singular']} “{label}” deleted.")
        return redirect(back)

    return render(
        request,
        "adminpanel/delete.html",
        {
            "nav_items": nav_items(resource, request.user),
            "page_title": f"Delete {meta['singular']}",
            "resource": resource,
            "meta": meta,
            "object": obj,
        },
    )


# ---------------------------------------------------------------------------
# Drafts, publishing, version history
# ---------------------------------------------------------------------------


def _page_admin(pk):
    return redirect("adminpanel_change", resource="pages", pk=pk)


@staff_required
def page_create_draft(request, pk):
    page = get_object_or_404(Page, pk=pk, draft_of__isnull=True)
    if request.method != "POST":
        return _page_admin(pk)
    draft = versioning.create_draft(page, _who(request))
    messages.success(
        request,
        "Draft created. Edit its sections below, preview it, then publish it when ready. "
        "Visitors still see the live page.",
    )
    return _page_admin(draft.pk)


@staff_required
def page_publish_draft(request, pk):
    draft = get_object_or_404(Page, pk=pk, draft_of__isnull=False)
    if request.method != "POST":
        return _page_admin(pk)
    live = versioning.publish_draft(draft, _who(request))
    messages.success(request, f"Draft published. “{live.title}” is now live. The previous version is in its history.")
    return _page_admin(live.pk)


@staff_required
def revision_restore(request, pk):
    rev = get_object_or_404(Revision, pk=pk)
    back = request.POST.get("back") or reverse("adminpanel_dashboard")
    if not url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}):
        back = reverse("adminpanel_dashboard")
    if request.method != "POST":
        return redirect(back)
    try:
        obj = versioning.restore(rev, _who(request))
    except ValueError as e:
        messages.error(request, str(e))
        return redirect(back)
    messages.success(
        request,
        f"Restored “{obj}” to the version of {timezone.localtime(rev.created_at):%b %d, %Y %H:%M}. "
        "The version before restoring is kept in the history.",
    )
    return redirect(back)


@staff_required
def revision_to_draft(request, pk):
    """Open an old page version as a draft, to check and adjust it before it goes live."""
    rev = get_object_or_404(Revision, pk=pk, content_type__model="page")
    page = get_object_or_404(Page, pk=rev.object_id)
    if request.method != "POST" or "sections" not in rev.data:
        return _page_admin(page.pk)
    draft = versioning.create_draft(
        page.draft_of or page,
        _who(request),
        data=rev.data,
        title_note=f"from the version of {timezone.localtime(rev.created_at):%b %d, %Y %H:%M}",
    )
    messages.success(request, "That version is now a draft. Check it, then publish it to make it live.")
    return _page_admin(draft.pk)


EXPORT_FIELDS = (
    "reference", "created_at", "status", "owner", "next_action", "due_date", "name", "organisation", "email", "phone",
    "reply_by", "services", "engagement", "interest", "message", "timing", "budget", "source", "page", "internal_notes",
)  # fmt: skip


@staff_required
def enquiries_export(request):
    """Every enquiry as a spreadsheet (CSV) for the lead register."""
    if is_demo(request.user):
        raise Http404("Unknown resource")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="enquiries-{timezone.localdate():%Y-%m-%d}.csv"'
    response.write("\ufeff")  # so Excel reads accents correctly
    writer = csv.writer(response)
    writer.writerow(EXPORT_FIELDS)
    for message in ContactMessage.objects.select_related("owner"):
        row = []
        for name in EXPORT_FIELDS:
            value = getattr(message, name)
            value = f"{timezone.localtime(value):%Y-%m-%d %H:%M}" if isinstance(value, datetime) else str(value or "")
            # a cell starting with one of these would run as a formula in Excel
            row.append("'" + value if value[:1] in "=+-@\t\r" and value else value)
        writer.writerow(row)
    return response


@staff_required
def contact_mark_read(request, pk):
    if is_demo(request.user):  # messages are private and shared, even with a private trial copy
        raise Http404("Unknown resource")
    contact = get_object_or_404(ContactMessage, pk=pk)
    if request.method == "POST":
        contact.is_read = not contact.is_read
        contact.save(update_fields=["is_read"])
        messages.success(request, f"Marked as {'read' if contact.is_read else 'unread'}.")
    back = request.META.get("HTTP_REFERER", "")
    if not url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}):
        back = reverse("adminpanel_list", kwargs={"resource": "messages"})
    return redirect(back)
