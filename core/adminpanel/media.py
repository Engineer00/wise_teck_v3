"""Admin panel → Media library: every uploaded photo in one place.

Shows where each file is used (with a link to that screen), uploads new photos (shrunk and cleaned like every other
upload, core/images.py) and copies a file's link to paste into any "…or image link" field, so one photo can be used
in many places. A file can only be deleted when nothing on the website uses it; its WebP copies go with it.
"""

import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

from django.apps import apps
from django.conf import settings
from django.contrib import messages
from django.core.files.storage import default_storage
from django.db import models
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.text import get_valid_filename

from .. import images
from ..models import FooterLink, Item, Revision, Section, SiteSettings
from ..permissions import staff_required
from .views import RESOURCES, nav_items

PHOTO_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg")
UPLOAD_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif")  # no SVG uploads here: an SVG can carry scripts
MAX_UPLOAD = 15 * 1024 * 1024
LIBRARY_DIR = "library"
SKIP_MODELS = {"revision", "dailyvisit", "dailyvisitor", "attempt", "lighthouserun"}  # system records


def _root():
    return Path(settings.MEDIA_ROOT).resolve()


def _files():
    """[{name, url, size, thumb}] for every uploaded file (not the generated WebP copies)."""
    root, out = _root(), []
    if not root.exists():
        return out
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name.startswith(".") or path.suffix == ".tmp":
            continue
        rel = path.relative_to(root).as_posix()
        if rel.split("/", 1)[0] == images.VARIANT_DIR:
            continue
        stem = rel.rsplit(".", 1)[0]
        small = f"{images.VARIANT_DIR}/{stem}-480.webp"
        is_photo = path.suffix.lower() in PHOTO_EXT
        out.append(
            {
                "name": rel,
                "file": path.name,
                "folder": "" if "/" not in rel else rel.rsplit("/", 1)[0],
                "url": settings.MEDIA_URL + rel,
                "size": path.stat().st_size,
                "is_photo": is_photo,
                "thumb": settings.MEDIA_URL + (small if is_photo and (root / small).exists() else rel),
            }
        )
    return out


def _where(obj):
    """(label, admin link) for the screen where this record is edited."""
    by_model = {meta["model"]: slug for slug, meta in RESOURCES.items()}
    if isinstance(obj, Item):
        return f"Card in “{obj.section}”", reverse("adminpanel_change", args=["sections", obj.section_id])
    if isinstance(obj, FooterLink):
        return f"Footer link in “{obj.column}”", reverse("adminpanel_change", args=["footer", obj.column_id])
    if isinstance(obj, SiteSettings):
        return "Site Settings", reverse("adminpanel_change", args=["site-settings", obj.pk])
    slug = by_model.get(type(obj))
    if slug is None:
        return str(obj), ""
    label = f"{RESOURCES[slug]['singular']}: {obj}"
    if isinstance(obj, Section):
        label = f"Section “{obj}” on {obj.page.title}"
    return label, reverse("adminpanel_change", args=[slug, obj.pk])


def usage():
    """{file name: [(label, link)]} for every place on the website that uses a file: photo fields, and /media/
    links typed into any text field (image links, blog text…)."""
    pattern = re.compile(re.escape(settings.MEDIA_URL) + r"""([^"'\s<>()?#]+)""")
    used = {}
    for model in apps.get_app_config("core").get_models():
        if model._meta.model_name in SKIP_MODELS:
            continue
        file_fields = [f.name for f in model._meta.fields if isinstance(f, models.FileField)]
        text_fields = [f.name for f in model._meta.fields if isinstance(f, (models.CharField, models.TextField))]
        if not file_fields and not text_fields:
            continue
        for obj in model.objects.all():
            names = {str(getattr(obj, f)) for f in file_fields if getattr(obj, f)}
            for f in text_fields:
                value = getattr(obj, f) or ""
                if settings.MEDIA_URL in value:
                    names.update(unquote(m) for m in pattern.findall(value))
            for name in names:
                used.setdefault(name, []).append(_where(obj))
    return used


def in_history(names):
    """The subset of names that an older version (version history) still refers to."""
    blob = "\n".join(json.dumps(r.data) for r in Revision.objects.only("data"))
    return {n for n in names if n in blob}


def _human(size):
    for unit in ("bytes", "KB", "MB"):
        if size < 1024 or unit == "MB":
            return f"{size:.0f} {unit}" if unit == "bytes" else f"{size:.1f} {unit}"
        size /= 1024


@staff_required
def library(request):
    files, used = _files(), usage()
    history = in_history([f["name"] for f in files if f["name"] not in used])
    for f in files:
        f["used_in"] = used.get(f["name"], [])
        f["state"] = "used" if f["used_in"] else ("history" if f["name"] in history else "unused")
        f["size_label"] = _human(f["size"])
    counts = {k: sum(f["state"] == k for f in files) for k in ("used", "history", "unused")}
    show = request.GET.get("show", "")
    q = request.GET.get("q", "").strip().lower()
    shown = [f for f in files if (not show or f["state"] == show) and (not q or q in f["name"].lower())]
    return render(
        request,
        "adminpanel/media.html",
        {
            "nav_items": nav_items("media"),
            "page_title": "Media Library",
            "files": shown,
            "total": len(files),
            "counts": counts,
            "show": show,
            "q": request.GET.get("q", ""),
            "total_size": _human(sum(f["size"] for f in files)),
            "accept": ",".join(UPLOAD_EXT),
        },
    )


def _check_upload(upload):
    """An error message, or '' when the upload is a real photo of an allowed type and size."""
    if not upload.name.lower().endswith(UPLOAD_EXT):
        return f"“{upload.name}”: only JPG, PNG, WebP or GIF photos."
    if upload.size > MAX_UPLOAD:
        return f"“{upload.name}”: larger than {MAX_UPLOAD // (1024 * 1024)} MB."
    try:
        from PIL import Image

        upload.seek(0)
        with Image.open(upload) as im:
            im.verify()
        upload.seek(0)
    except Exception:
        return f"“{upload.name}” is not a readable photo."
    return ""


@staff_required
def upload(request):
    back = reverse("adminpanel_media")
    if request.method != "POST":
        return redirect(back)
    files = request.FILES.getlist("files")
    if not files:
        messages.error(request, "Choose one or more photos to upload.")
        return redirect(back)
    saved, errors = [], []
    for f in files:
        problem = _check_upload(f)
        if problem:
            errors.append(problem)
            continue
        smaller = images.optimise(f)  # turned upright, resized, metadata removed (same as every upload)
        content = smaller if smaller is not None else f
        name = get_valid_filename(PurePosixPath(f.name).name) or "photo.jpg"
        saved.append(default_storage.save(f"{LIBRARY_DIR}/{name}", content))
    if saved:
        messages.success(
            request,
            f"{len(saved)} photo{'s' if len(saved) != 1 else ''} uploaded. Use “Copy link” and paste it into any "
            "“…or image link” field.",
        )
    for e in errors:
        messages.error(request, e)
    return redirect(f"{back}?show=unused" if saved else back)


def _safe_name(name):
    """The file for a media-relative name, or None if it is outside the media folder, a WebP copy or missing."""
    if not name or name.split("/", 1)[0] == images.VARIANT_DIR:
        return None
    root = _root()
    path = (root / name).resolve()
    if root not in path.parents or not path.is_file():
        return None
    return path


@staff_required
def delete(request):
    back = reverse("adminpanel_media")
    if request.method != "POST":
        return redirect(back)
    name = request.POST.get("name", "")
    path = _safe_name(name)
    if path is None:
        messages.error(request, "That file does not exist.")
        return redirect(back)
    places = usage().get(name)
    if places:
        messages.error(
            request, f"“{path.name}” is used in {len(places)} place(s) on the website, so it was not deleted."
        )
        return redirect(back)
    stem = name.rsplit(".", 1)[0]
    for copy in (_root() / images.VARIANT_DIR).glob(f"{stem}-*.webp"):
        copy.unlink(missing_ok=True)
    path.unlink()
    messages.success(request, f"“{path.name}” deleted.")
    return redirect(request.POST.get("back_query") and f"{back}?{request.POST['back_query']}" or back)
