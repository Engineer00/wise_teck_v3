from django import forms

from .models import ContactMessage, Service


class ContactForm(forms.ModelForm):
    website = forms.CharField(required=False)  # spam trap: hidden from people, bots fill it in

    class Meta:
        model = ContactMessage
        fields = ["name", "phone", "email", "interest", "message"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["phone"].required = True  # as in the design: name and phone are required, email optional

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("Spam detected.")
        return ""


class QuoteForm(ContactForm):
    """The request-a-quote form. The options are the offers that are switched on, plus the section's own extra
    engagement options, so a hidden offer can neither be chosen nor submitted."""

    services = forms.MultipleChoiceField(required=False)
    engagement = forms.ChoiceField(required=False)
    consent = forms.BooleanField(required=True)

    class Meta(ContactForm.Meta):
        fields = [
            "name",
            "organisation",
            "email",
            "phone",
            "reply_by",
            "services",
            "engagement",
            "message",
            "timing",
            "budget",
            "consent",
            "source",
        ]

    def __init__(self, *args, extra_engagements=(), **kwargs):
        super().__init__(*args, **kwargs)
        offers = Service.objects.filter(is_active=True).exclude(code="")
        self.fields["services"].choices = [(o.code, o.form_name or o.name) for o in offers if o.kind == "service"]
        self.fields["engagement"].choices = [(o.code, o.name) for o in offers if o.kind == "engagement"] + [
            (label, label) for label in extra_engagements
        ]
        self.fields["phone"].required = False  # an email address or a phone number: at least one of them
        self.fields["message"].required = True

    def clean_services(self):
        names = dict(self.fields["services"].choices)
        return ", ".join(names[c] for c in self.cleaned_data["services"])[:300]

    def clean_engagement(self):
        return dict(self.fields["engagement"].choices).get(self.cleaned_data["engagement"], "")

    def clean(self):
        data = super().clean()
        phone = (data.get("phone") or "").strip()
        if phone and sum(c.isdigit() for c in phone) < 7:
            self.add_error("phone", "Please check the phone number.")
        elif not phone and not data.get("email") and "email" not in self.errors:
            self.add_error("email", "Please leave an email address or a phone number.")
            self.add_error("phone", "Please leave an email address or a phone number.")
        return data
