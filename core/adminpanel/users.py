"""Admin panel → Users: who may sign in to the panel, and as what.

Two roles: Admin (superuser: everything, including this screen) and Editor (staff: all website content, but not
users). Only Admins open this screen. Guards: nobody can demote, deactivate or delete themselves, and there is
always at least one active Admin, so the panel can never be locked out from inside it.
"""

from functools import wraps

from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model, password_validation, update_session_auth_hash
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from ..permissions import staff_required
from .forms import StyledForm
from .views import nav_items

User = get_user_model()
ROLES = [("editor", "Editor: all website content, not users"), ("admin", "Admin: everything, including users")]


def admin_only(view):
    """Signed-in Admins only; an Editor is sent back to the dashboard with a message (not to the sign-in page)."""

    @staff_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_superuser:
            messages.error(request, "Only an Admin can manage users.")
            return redirect("adminpanel_dashboard")
        return view(request, *args, **kwargs)

    return wrapped


def role_of(user):
    if not user.is_staff:
        return "none"
    return "admin" if user.is_superuser else "editor"


def other_active_admins(user):
    return User.objects.filter(is_active=True, is_staff=True, is_superuser=True).exclude(pk=user.pk).exists()


class UserForm(StyledForm):
    role = forms.ChoiceField(choices=ROLES, initial="editor")
    password1 = forms.CharField(label="Password", strip=False, required=False, widget=forms.PasswordInput)
    password2 = forms.CharField(label="Password again", strip=False, required=False, widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active"]
        labels = {"is_active": "Can sign in"}
        help_texts = {
            "username": "Used to sign in. Letters, digits and @ . + - _ only.",
            "is_active": "Untick to block this account without deleting it (its changes stay in the history).",
        }

    def __init__(self, *args, editor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.editor = editor  # the signed-in Admin doing the change
        self.is_new = self.instance.pk is None
        for name in ("password1", "password2"):
            self.fields[name].widget.attrs["autocomplete"] = "new-password"
        if self.is_new:
            self.fields["password1"].required = self.fields["password2"].required = True
        else:
            self.fields["role"].initial = role_of(self.instance) if self.instance.is_staff else "editor"
            self.fields["password1"].label = "New password"
            self.fields["password1"].help_text = "Leave both empty to keep the current password."
            self.fields["password2"].label = "New password again"
        if not self.is_new and self.instance == editor:
            self.fields["role"].disabled = True
            self.fields["is_active"].disabled = True
            self.fields["role"].help_text = "You cannot change your own role or block yourself."
        self.fields["password1"].help_text = self.fields["password1"].help_text or (
            "At least 8 characters; not like the username or email, and not a common password."
        )

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 or p2:
            if p1 != p2:
                self.add_error("password2", "The two passwords do not match.")
            else:
                probe = self.instance
                for f in ("username", "first_name", "last_name", "email"):
                    if f in data:
                        setattr(probe, f, data[f])
                try:
                    password_validation.validate_password(p1, probe)
                except forms.ValidationError as e:
                    self.add_error("password1", e)
        if not self.is_new and role_of(self.instance) == "admin":
            loses_admin = data.get("role") != "admin" or not data.get("is_active", True)
            if loses_admin and not other_active_admins(self.instance):
                raise forms.ValidationError("This is the only active Admin. Make another user an Admin first.")
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = True
        user.is_superuser = self.cleaned_data["role"] == "admin"
        if self.cleaned_data.get("password1"):
            user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


def _ctx(request, **extra):
    return {"nav_items": nav_items("users"), **extra}


@admin_only
def user_list(request):
    q = request.GET.get("q", "").strip()
    users = User.objects.order_by("-is_superuser", "-is_active", "username")
    if q:
        users = users.filter(
            Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q)
        )
    rows = [{"user": u, "role": role_of(u)} for u in users]
    return render(
        request,
        "adminpanel/users.html",
        _ctx(request, page_title="Users", rows=rows, q=q, total_count=len(rows)),
    )


def _user_form(request, user=None):
    form = UserForm(request.POST or None, instance=user, editor=request.user)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        if saved == request.user and form.cleaned_data.get("password1"):
            update_session_auth_hash(request, saved)  # changing your own password keeps you signed in
        messages.success(request, f"User “{saved.username}” {'created' if user is None else 'updated'}.")
        return redirect("adminpanel_users")
    title = "Add User" if user is None else f"Edit User · {user.username}"
    groups = [
        ("Account", [form["username"], form["first_name"], form["last_name"], form["email"]]),
        ("Access", [form["role"], form["is_active"]]),
        ("Password", [form["password1"], form["password2"]]),
    ]
    return render(
        request,
        "adminpanel/user_form.html",
        _ctx(request, page_title=title, form=form, groups=groups, object=user, is_self=user == request.user),
    )


@admin_only
def user_add(request):
    return _user_form(request)


@admin_only
def user_change(request, pk):
    return _user_form(request, get_object_or_404(User, pk=pk))


@admin_only
def user_delete(request, pk):
    user = get_object_or_404(User, pk=pk)
    problem = ""
    if user == request.user:
        problem = "You cannot delete your own account."
    elif role_of(user) == "admin" and user.is_active and not other_active_admins(user):
        problem = "This is the only active Admin, so it cannot be deleted."
    if request.method == "POST" and not problem:
        name = user.username
        user.delete()  # their past changes stay in the history (the author shows as “—”)
        messages.success(request, f"User “{name}” deleted.")
        return redirect("adminpanel_users")
    return render(
        request,
        "adminpanel/user_delete.html",
        _ctx(request, page_title="Delete User", object=user, problem=problem),
    )
