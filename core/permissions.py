"""Who may open the admin panel and the staff-only previews."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import redirect
from django.utils.datastructures import MultiValueDict
from django.utils.http import url_has_allowed_host_and_scheme

# Members of this group may open every admin screen but change nothing: an account to show prospective clients
# (made by `manage.py create_demo_user`). Contact-form messages stay hidden from them.
DEMO_GROUP = "Demo viewer"
DEMO_NOTICE = "Demo account: you can open every screen, but nothing you change is saved."
# With private trials on (core/trial.py) the demo account works in its own copy of the content instead
TRIAL_NOTICE = (
    "Demo: this is your own private copy of the website. Change anything and see it on the site: "
    "nobody else sees your changes, and your copy is deleted after {hours} hours. Photo uploads are switched off."
)
UPLOADS_OFF_NOTICE = "Photo uploads are switched off in the demo. Your other changes were saved in your private copy."
READ_ONLY_METHODS = {"GET", "HEAD", "OPTIONS"}


def is_demo(user):
    """True for a signed-in member of the demo group. A superuser is never treated as a demo account."""
    return user.is_authenticated and not user.is_superuser and user.groups.filter(name=DEMO_GROUP).exists()


def _back(request):
    back = request.META.get("HTTP_REFERER", "")
    if url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}):
        return back
    return request.get_full_path()


def staff_required(view):
    """Signed-in staff only; everyone else goes to the admin sign-in page. A demo account may look but not save:
    any request other than GET / HEAD / OPTIONS is turned away with a notice. With a private trial copy
    (core/trial.py) it may save, but only into that copy, and without photo uploads (the demo's file storage is
    shared and read-only)."""

    @wraps(view)
    def guarded(request, *args, **kwargs):
        if request.method not in READ_ONLY_METHODS and is_demo(request.user):
            if not getattr(request, "demo_trial", None):
                messages.info(request, DEMO_NOTICE)
                return redirect(_back(request))
            if request.FILES:
                request._files = MultiValueDict()
                messages.info(request, UPLOADS_OFF_NOTICE)
        return view(request, *args, **kwargs)

    return login_required(login_url="adminpanel_login")(
        user_passes_test(lambda u: u.is_staff, login_url="adminpanel_login")(guarded)
    )
