import json
import logging
from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import transaction
from django.db.models import Prefetch
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import cache_page
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import lighthouse, throttle, trial, versioning
from . import seo as seo_data
from .forms import ContactForm, QuoteForm
from .models import (
    BlogPost,
    ContactMessage,
    Detail,
    FooterLink,
    Item,
    NavItem,
    Page,
    Project,
    Revision,
    Section,
    Service,
    SiteSettings,
    SuccessStory,
)
from .offers import Hidden
from .permissions import staff_required


def shared_cache(seconds):
    """cache_page for everyone, except a demo visitor working in a private trial copy (core/trial.py): their
    private pages must never land in the copy that other visitors get."""

    def decorate(view):
        cached = cache_page(seconds)(view)

        @wraps(view)
        def choose(request, *args, **kwargs):
            return (view if trial.active(request) else cached)(request, *args, **kwargs)

        return choose

    return decorate


log = logging.getLogger(__name__)


def notify_new_message(msg):
    """Email the addresses in Site settings → 'Send contact form alerts to'."""
    to = [a.strip() for a in SiteSettings.load().notify_email.split(",") if a.strip()]
    if not to:
        return True
    rows = [
        ("Reference", msg.reference),
        ("Name", msg.name),
        ("Organisation", msg.organisation),
        ("Email", msg.email),
        ("Phone", msg.phone),
        ("Best way to reply", msg.reply_by),
        ("Interested in", msg.interest),
        ("Services", msg.services),
        ("Engagement", msg.engagement),
        ("Timing", msg.timing),
        ("Budget", msg.budget),
        ("Sent from", msg.page),
    ]
    body = "\n".join(f"{label}: {value}" for label, value in rows if value) + f"\n\nMessage:\n{msg.message}\n"
    try:
        send_mail(f"New contact message: {msg.name}", body, settings.DEFAULT_FROM_EMAIL, to)
    except Exception:  # the message is saved either way; never show a mail error to the visitor
        log.exception("Could not send the contact form alert")
        ContactMessage.objects.filter(pk=msg.pk).update(alert_pending=True)  # manage.py retry_alerts sends it later
        return False
    ContactMessage.objects.filter(pk=msg.pk, alert_pending=True).update(alert_pending=False)
    return True


def _fill(text, msg):
    return text.replace("{ref}", msg.reference).replace("{name}", msg.name)


def acknowledge(msg):
    """Confirmation email to the sender (Site Settings → Confirmation email text; empty = off)."""
    site = SiteSettings.load()
    if not (msg.email and site.ack_body.strip()):
        return
    subject = _fill(site.ack_subject or site.seo_name, msg).replace("\n", " ").replace("\r", " ")
    try:
        send_mail(subject, _fill(site.ack_body, msg), settings.DEFAULT_FROM_EMAIL, [msg.email])
    except Exception:
        log.exception("Could not send the confirmation email")


def _same_enquiry(msg):
    """The same person sending the same text again within a day (double click, page reload): the first record."""
    since = timezone.now() - timedelta(days=1)
    return ContactMessage.objects.filter(
        created_at__gte=since, email=msg.email, phone=msg.phone, message=msg.message
    ).first()


def _quote_initial(request):
    """Links can pre-select options: /contact/?service=ai-automation&engagement=project#quote"""
    source = " / ".join(request.GET[k][:60] for k in ("utm_source", "utm_medium", "utm_campaign") if request.GET.get(k))
    referrer = request.META.get("HTTP_REFERER", "")
    return {
        "services": request.GET.getlist("service"),
        "engagement": request.GET.get("engagement", ""),
        "source": (source or referrer)[:200],
    }


def _sections(request, page):
    """The page's sections without anything that belongs to a hidden offer or page (core/offers.py)."""
    request.hidden_links = Hidden()
    return request.hidden_links.prune(page.sections.all())


def _paginate(request, sections):
    """Split the page's blog / story list into numbered pages (?page=2). Returns the page object or None."""
    current = None
    raw = request.GET.get("page")
    for s in sections:
        if not s.paginated:
            continue
        rows = s.feed_queryset()
        if s.layout == "projects":
            tabs = {}
            for p in rows.select_related("service"):
                if p.tab_code:
                    place = (bool(p.tab), p.service.display_order if p.service else 0, p.tab_name)
                    tab = tabs.setdefault(p.tab_code, {"name": p.tab_name, "shown": 0, "place": place})
                    tab["shown"] += 1
            s.filters = sorted(({"code": code, **tab} for code, tab in tabs.items()), key=lambda t: t["place"])
            s.filter_total = rows.count()
            s.filter_on = request.GET.get("service", "")
            if s.filter_on:
                in_tab = [p.pk for p in rows.select_related("service") if p.tab_code == s.filter_on]
                rows = rows.filter(pk__in=in_tab) if in_tab else rows.filter(service__code=s.filter_on)
        paginator = Paginator(rows, s.per_page)
        if raw is None:
            s.page_obj = paginator.page(1)
        else:
            try:
                s.page_obj = paginator.page(raw)
            except (EmptyPage, PageNotAnInteger):
                raise Http404("No such page") from None
        current = current or s.page_obj
    return current


def _page_qs():
    sections_qs = Section.objects.filter(is_active=True).prefetch_related(
        Prefetch("items", queryset=Item.objects.order_by("order", "id")),
        Prefetch("details", queryset=Detail.objects.order_by("order", "id")),
    )
    return Page.objects.prefetch_related(Prefetch("sections", queryset=sections_qs))


def _render_page(request, obj, extra=None):
    sections = _sections(request, obj)
    _paginate(request, sections)
    return render(
        request,
        "page.html",
        {
            "page": obj,
            "sections": sections,
            "form": QuoteForm() if any(s.layout == "quote_form" for s in sections) else None,
            "is_home": (obj.draft_of or obj).slug == "home",
            "uses_three": any(s.uses_three for s in sections),
            "seo": seo_data.page_seo(request, obj, sections, preview=True),
            **(extra or {}),
        },
    )


def page(request, slug="home"):
    versioning.publish_due()  # scheduled drafts go live on the first visit after their time
    obj = get_object_or_404(_page_qs().live(), slug=slug, is_active=True)
    sections = _sections(request, obj)
    if request.hidden_links.url(obj.get_absolute_url()):
        raise Http404("This offer is switched off")
    if request.GET.get("page") == "1":  # page 1 has one address: the page itself
        return redirect(obj.get_absolute_url(), permanent=True)
    paged = _paginate(request, sections)
    form = None
    quote = next((s for s in sections if s.layout == "quote_form"), None)
    if quote or any(s.layout == "contact" for s in sections):
        anchor = (quote.anchor if quote else "") or "contact-form"
        options = {"extra_engagements": quote.list_lines} if quote else {}
        make_form = QuoteForm if quote else ContactForm
        if request.method == "POST":
            form = make_form(request.POST, **options)
            if throttle.blocked("contact", request):
                form.add_error(
                    None, "Thank you, we already have your messages. Please wait a few minutes before sending more."
                )
            elif form.is_valid():
                throttle.hit("contact", request)
                msg = form.save(commit=False)
                msg.page = request.path
                earlier = _same_enquiry(msg) if quote else None
                if earlier is None:
                    msg.save()
                    notify_new_message(msg)
                    acknowledge(msg)
                messages.success(request, _fill(SiteSettings.load().contact_success, earlier or msg))
                return redirect(f"{request.path}#{anchor}")
        else:
            initial = _quote_initial(request) if quote else {"interest": request.GET.get("interest", "")}
            form = make_form(initial=initial, **options)
    return render(
        request,
        "page.html",
        {
            "page": obj,
            "sections": sections,
            "form": form,
            "is_home": obj.slug == "home",
            "uses_three": any(s.uses_three for s in sections),
            "seo": seo_data.page_seo(request, obj, sections, paged=paged),
        },
    )


def _list_page(slug):
    """The list page (Blog / Success stories): breadcrumb parent and its call-to-action band."""
    parent = Page.objects.live().filter(slug=slug, is_active=True).first()
    secs = Hidden().prune(parent.sections.filter(is_active=True)) if parent else []
    cta = [s for s in secs if s.layout == "cta"][:1]
    label = next(
        (s.crumb_list[-1][0] for s in secs if s.layout == "page_hero" and s.crumb_list), parent.title if parent else ""
    )
    return parent, label, cta


def _more_title(parent, layout):
    """Heading above the other posts on a post's page: the list section's "Second heading"."""
    return parent.sections.filter(layout=layout).values_list("sub_title", flat=True).first() if parent else ""


def blog_detail(request, slug):
    post = get_object_or_404(BlogPost.objects.live(), slug=slug)
    parent, label, cta = _list_page("blog")
    more = BlogPost.objects.live().exclude(pk=post.pk)[:3]
    return render(
        request,
        "detail.html",
        {
            "kind": "blog",
            "obj": post,
            "parent": parent,
            "parent_label": label or "Blog",
            "cta": cta,
            "more": more,
            "more_title": _more_title(parent, "blog_list") or "More Articles",
            "title": post.title,
            "eyebrow": post.category,
            "image": post.img,
            "description": post.short_description,
            "meta": [
                x for x in [post.published_at.strftime("%b %d, %Y") if post.published_at else "", post.author] if x
            ],
            "seo": seo_data.detail_seo(
                request, "blog", post, post.title, post.short_description, post.img, parent, label or "Blog"
            ),
        },
    )


def project_detail(request, slug):
    project = get_object_or_404(Project.objects.live().select_related("service"), slug=slug)
    parent, label, cta = _list_page("portfolio")
    grid = parent.sections.filter(layout="projects", is_active=True).first() if parent else None
    labels = (grid or Section(layout="projects")).project_labels
    others = Project.objects.live().exclude(pk=project.pk).select_related("service")
    same = [p for p in others if p.service_id == project.service_id]
    more = (same + [p for p in others if p.service_id != project.service_id])[:3]
    return render(
        request,
        "detail.html",
        {
            "kind": "project",
            "obj": project,
            "facts": [
                (name, text)
                for name, text in zip(labels, project.facts, strict=True)
                if text.strip() and text != project.tools
            ],
            "tools": [t.strip() for t in project.tools.split(",") if t.strip()],
            "tools_label": labels[3],
            "quote_url": f"/contact/?service={project.service.code}#quote" if project.service else "/contact/#quote",
            "more": more,
            "more_title": _more_title(parent, "projects") or "More Projects",
            "parent": parent,
            "parent_label": label or "Portfolio",
            "cta": cta,
            "title": project.title,
            "eyebrow": project.get_kind_display(),
            "image": project.img,
            "image_alt": project.image_alt,
            "meta": [
                x
                for x in [
                    project.service.name if project.service else "",
                    f"{project.completed_on:%B %Y}" if project.completed_on else "",
                ]
                if x
            ],
            "seo": seo_data.detail_seo(
                request,
                "project",
                project,
                project.title,
                project.short_description,
                project.img,
                parent,
                label or "Portfolio",
            ),
        },
    )


def story_detail(request, slug):
    story = get_object_or_404(SuccessStory.objects.live(), slug=slug)
    parent, label, cta = _list_page("success-stories")
    more = SuccessStory.objects.live().exclude(pk=story.pk)[:2]
    return render(
        request,
        "detail.html",
        {
            "kind": "story",
            "obj": story,
            "parent": parent,
            "parent_label": label or "Success Stories",
            "cta": cta,
            "more": more,
            "more_title": "More Success Stories",
            "title": story.title,
            "eyebrow": story.category,
            "image": story.img,
            "description": story.short_description,
            "meta": [x for x in [story.client_name, story.category] if x],
            "seo": seo_data.detail_seo(
                request,
                "story",
                story,
                story.title,
                story.short_description,
                story.img,
                parent,
                label or "Success Stories",
            ),
        },
    )


# ------------------------------------------------------------------------------------------ previews (staff only)
@staff_required
def preview_page(request, pk):
    """A draft (or an unpublished page) exactly as visitors would see it."""
    obj = get_object_or_404(_page_qs(), pk=pk)
    if obj.is_draft:
        label = f"Draft of “{obj.draft_of.title}” · not visible to visitors"
        if obj.publish_at:
            label += f" · goes live {timezone.localtime(obj.publish_at):%b %d, %Y %H:%M}"
    else:
        label = "Live page" if obj.is_active else "Unpublished page · not visible to visitors"
    return _render_page(request, obj, {"preview": {"label": label, "back": f"/admin/pages/{obj.pk}/change/"}})


@staff_required
def preview_revision(request, pk):
    """An old version of a page, drawn from its saved copy. Nothing on the site is changed."""
    rev = get_object_or_404(Revision, pk=pk)
    live = Page.objects.filter(pk=rev.object_id).first()
    if rev.content_type.model != "page" or live is None or "sections" not in rev.data:
        return redirect("adminpanel_dashboard")
    with transaction.atomic():
        temp = versioning.create_draft(live, data=rev.data)
        response = _render_page(
            request,
            _page_qs().get(pk=temp.pk),
            {
                "preview": {
                    "label": f"Saved version · {timezone.localtime(rev.created_at):%b %d, %Y %H:%M} · {rev.reason}",
                    "back": f"/admin/pages/{live.pk}/change/#history",
                }
            },
        )
        transaction.set_rollback(True)  # the temporary copy is thrown away
    return response


# ------------------------------------------------------------------------------------------ Lighthouse
@csrf_exempt  # called by the GitHub workflow with a shared secret, not from a browser form
@require_POST
def lighthouse_report(request):
    """Receives the daily Lighthouse results (core/lighthouse.py). Unknown without LIGHTHOUSE_TOKEN set."""
    if not settings.LIGHTHOUSE_TOKEN:
        raise Http404
    if not lighthouse.token_ok(request.headers.get("Authorization", "")):
        return JsonResponse({"error": "wrong token"}, status=403)
    if len(request.body) > 1_000_000:
        return JsonResponse({"error": "too large"}, status=413)
    try:
        run = lighthouse.save(json.loads(request.body))
    except (ValueError, UnicodeDecodeError) as e:  # json.JSONDecodeError is a ValueError
        return JsonResponse({"error": str(e)[:200]}, status=400)
    return JsonResponse({"saved": run.pk, "results": len(run.results)}, status=201)


# ------------------------------------------------------------------------------------------ search engines
def robots_txt(request):
    site = SiteSettings.load()
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /adminpanel/",
        "Disallow: /preview/",
        "Disallow: /api/",
        "Allow: /",
        "",
    ]
    extra = site.robots_extra.strip()
    if extra:
        lines += [extra, ""]
    lines.append(f"Sitemap: {seo_data.base_url(request, site)}/sitemap.xml")
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


@shared_cache(60 * 15)
def sitemap_xml(request):
    """Every published, indexable page, blog post and full success story, with its last change date."""
    from django.contrib.contenttypes.models import ContentType
    from django.db.models import Max
    from django.utils.html import escape

    site = SiteSettings.load()
    base = seo_data.base_url(request, site)
    ct = ContentType.objects.get_for_model(Page)
    changed = dict(
        Revision.objects.filter(content_type=ct)
        .values("object_id")
        .annotate(m=Max("created_at"))
        .values_list("object_id", "m")
    )
    urls = []
    hidden = Hidden()
    for p in Page.objects.live().filter(is_active=True, noindex=False, canonical_url=""):
        if hidden.url(p.get_absolute_url()):
            continue
        last = max([d for d in (p.updated_at, changed.get(p.pk)) if d], default=None)
        urls.append((base + p.get_absolute_url(), last, "1.0" if p.slug == "home" else "0.8"))
    for b in BlogPost.objects.live():
        urls.append((base + b.get_absolute_url(), b.updated_at, "0.6"))
    for w in Project.objects.live():
        urls.append((base + w.get_absolute_url(), w.updated_at, "0.6"))
    for st in SuccessStory.objects.live().exclude(description=""):
        urls.append((base + st.get_absolute_url(), st.updated_at, "0.5"))
    body = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, last, prio in urls:
        body.append(
            f"  <url><loc>{escape(loc)}</loc>"
            + (f"<lastmod>{last.date().isoformat()}</lastmod>" if last else "")
            + f"<priority>{prio}</priority></url>"
        )
    body.append("</urlset>")
    return HttpResponse("\n".join(body) + "\n", content_type="application/xml; charset=utf-8")


@shared_cache(60 * 15)
def llms_txt(request):
    """/llms.txt: a plain-text guide to the site for AI assistants and AI search (llmstxt.org), built from the same
    pages as the sitemap, so it is always up to date."""
    site = SiteSettings.load()
    base = seo_data.base_url(request, site)

    def line(title, url, text):
        text = " ".join((text or "").split())
        return f"- [{title}]({base}{url})" + (f": {text}" if text else "")

    hidden = Hidden()
    pages = [
        p
        for p in Page.objects.live().filter(is_active=True, noindex=False, canonical_url="")
        if not hidden.url(p.get_absolute_url())
    ]
    offers = Service.objects.filter(is_active=True).exclude(code="")
    if offers:  # the commercial site: only what its menus lead to, not the education pages that keep their address
        linked = {
            "/",
            *NavItem.objects.values_list("url", flat=True),
            *FooterLink.objects.values_list("url", flat=True),
        }
        pages = [p for p in pages if p.get_absolute_url() in linked]
    out = [f"# {site.seo_name}", ""]
    if site.meta_description:
        out += [f"> {' '.join(site.meta_description.split())}", ""]
    if offers:
        out += ["## Services", ""] + [line(o.name, o.link_url, o.short_description) for o in offers] + [""]
    out += ["## Pages", ""] + [line(p.title, p.get_absolute_url(), p.meta_description) for p in pages]
    posts = list(BlogPost.objects.live())
    if posts:
        out += ["", "## Blog", ""] + [line(b.title, b.get_absolute_url(), b.short_description) for b in posts]
    projects = [] if hidden.url("/portfolio/") else list(Project.objects.live())
    if projects:
        out += ["", "## Portfolio", ""]
        out += [line(x.title, x.get_absolute_url(), x.short_description) for x in projects]
    facts = [("Location", site.address), ("Phone and WhatsApp", site.phone), ("Email", site.email)]
    if offers:
        out += ["", "## Contact", ""] + [f"- {k}: {' '.join(v.split())}" for k, v in facts if v]
        out += [line(site.apply_label, site.apply_url, "")]
    stories = [] if offers else list(SuccessStory.objects.live().exclude(description=""))
    if stories:
        out += ["", "## Success stories", ""]
        out += [line(st.client_name, st.get_absolute_url(), st.short_description) for st in stories]
    return HttpResponse("\n".join(out) + "\n", content_type="text/plain; charset=utf-8")


def not_found(request, exception=None):
    return render(request, "404.html", {"seo": seo_data.plain_seo(request, "Page not found")}, status=404)
