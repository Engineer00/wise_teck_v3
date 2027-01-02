"""Turn the site into Wise Teck's commercial website: WISETECK-01 "Website Content & Architecture", version 8
(1 January 2027). Fourteen pages: home, services + five service pages, engagement models, staff augmentation,
portfolio, about, contact, privacy and insights.

Kept from the specification's approval rules:
  * Staff augmentation and the 20 / 40 / 80 hour packages are shown (owner's decision, 2 January 2027). One switch hides
    staffing everywhere: Content → Services → Staff Augmentation → Show.
  * /portfolio/ stays hidden until a reviewed project is published (Content → Portfolio, or `build_portfolio`).
  * No prices, client names, ratings, guarantees or unverified figures.

Old pages with a commercial equivalent are hidden and redirect to it. The education pages keep their addresses, out
of the menu, until the Village website has an equivalent (specification p. 22: never redirect them to an unrelated
page). Every page and the settings are saved in the version history first.

    py -3.13 manage.py build_commercial --yes
"""

from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core import versioning
from core.models import (
    BlogPost,
    FooterColumn,
    FooterLink,
    Item,
    NavItem,
    Page,
    Redirect,
    Section,
    Service,
    SiteSettings,
    TeamMember,
)

QUOTE = "/contact/#quote"
REASON = "Before the commercial website (V8)"
AI, SHOP, VIDEO, MOBILE, SITES = (
    f"/services/{s}/" for s in ("ai-automation", "e-commerce", "video-editing", "mobile-app", "website-development")
)
MONTHLY = "/engagement-models/#monthly"
ALL_WORK = {"button_label": "See All Projects", "button_url": "/portfolio/#work"}


def photo(name):
    return f"seed/v3/{name}.jpg"


def quote(service="", engagement=""):
    query = "&".join(f"{k}={v}" for k, v in (("service", service), ("engagement", engagement)) if v)
    return f"/contact/?{query}#quote" if query else QUOTE


def S(layout, items=(), **fields):
    return {"layout": layout, "items": list(items), **fields}


def I(title="", **fields):  # noqa: E743 - short name keeps the content below readable
    return {"title": title, **fields}


def cards(*rows):
    return [I(title, icon=icon, text=text) for icon, title, text in rows]


def faq(*rows, **fields):
    return S("faq", [I(q, text=a) for q, a in rows], **{"title": "Frequently Asked Questions", "lined": True, **fields})


def band(title, text, label="Request a Quote", url=QUOTE):
    return S(
        "cta",
        anchor="cta",
        spacing="tight",
        title=title,
        subtitle=text,
        button_label=label,
        button_url=url,
        button2_label="Email Us",
        button2_url="{email}",
        button2_style="outline-light",
        button2_icon="fa-envelope",
    )


# The top banner's button, worded for its page: the header already says "Request a Quote"
BANNER_BUTTONS = {
    "Services": "Discuss Your Project",
    "AI Automation": "Discuss an Automation",
    "E-Commerce & Digital Marketing": "Discuss Your Store",
    "Video Editing": "Discuss Your Video",
    "Mobile Application Development": "Plan My App",
    "Website Development": "Plan My Website",
    "Engagement Models": "Ask Which Model Fits",
    "Portfolio": "Start a Similar Project",
}


def hero(name, title, highlight, text, image, alt, parent=(), **fields):
    crumbs = "\n".join(["Home | /", *parent, name])
    base = {
        "button_label": BANNER_BUTTONS.get(name, "Request a Quote"),
        "button_url": QUOTE,
        "visual": "photo",
        "image": photo(image) if image else "",
        "image_alt": alt,
    }
    return S("page_hero", title=title, highlight=highlight, subtitle=text, crumbs=crumbs, **{**base, **fields})


def service_page(
    code, name, title, highlight, lead, image, alt, outcomes, brief, flow, deliver, gets, questions, ask, note=""
):
    """One service page. `gets`: what the client receives; `ask`: heading and text of the closing band."""
    url = quote(code, "project")
    return [
        hero(
            name,
            title,
            highlight,
            lead,
            image,
            alt,
            parent=["Services | /services/"],
            button_url=url,
            button2_label="Monthly Support",
            button2_url=MONTHLY,
            button2_icon="fa-rotate",
        ),
        S(
            "cards",
            cards(*outcomes),
            title="What We Can Do for You",
            lined=True,
            columns=2,
            divider_after="a",
            note=note,
        ),
        S("projects", title="Related Work", lined=True, item_label="View project", feed_limit=3, **ALL_WORK),
        S(
            "steps",
            [I(t, icon=i, text=x) for i, t, x in flow],
            title="How It Works",
            lined=True,
            item_label="Step",
            note=f"**A typical request:** {brief}",
            divider_after="b",
        ),
        S(
            "split",
            eyebrow="What You Receive",
            title="Finished Work You Can Use",
            body=deliver,
            button_label="Compare Ways to Work",
            button_url="/engagement-models/",
            button_style="purple",
            visual="checklist",
            list_title="In your hands at the end",
            list_items="\n".join(gets),
        ),
        faq(*questions, divider_after="a"),
        band(*ask, url=url),
    ]


HOME_HERO = {
    "eyebrow": "WISE TECK · LAHORE, PAKISTAN",
    "button_label": "Tell Us What You Need",
    "button_url": QUOTE,
    "button2_label": "Explore Services",
    "button2_url": "/services/",
    "button2_icon": "fa-arrow-right",
}
HERO_TAGS = [
    I("AI Automation", icon="fa-robot", group="tags", link_url=AI),
    I("E-Commerce &|Digital Marketing", icon="fa-cart-shopping", group="tags", link_url=SHOP),
    I("Mobile App|Development", icon="fa-mobile-screen-button", group="tags", link_url=MOBILE),
    I("Video Editing", icon="fa-film", group="tags", link_url=VIDEO),
]

PAGES = {
    "home": (
        "Websites, Apps, AI, E-Commerce & Video Editing | Wise Teck",
        "Wise Teck in Lahore builds websites, mobile apps, online stores, AI automation and videos for businesses in Pakistan "
        "and worldwide. Request a quote.",
        [
            S(
                "home_hero",
                HERO_TAGS,
                title="Websites, apps, stores, videos and AI. One team.",
                highlight="One team.",
                subtitle="Tell us what is slowing your business down online. From Lahore, we build it, fix it or run it "
                "every month for businesses in Pakistan and worldwide.",
                **HOME_HERO,
            ),
            S(
                "offers",
                anchor="services",
                item_group="service",
                columns=3,
                motif="services",
                title="What Do You Need Done?",
                lined=True,
                subtitle="Pick one service or combine them: we can build your store, edit its product videos and automate "
                "the follow-up.",
                item_label="View service",
                divider_after="a",
            ),
            S(
                "home_about",
                anchor="who-we-serve",
                eyebrow="Who We Serve",
                title="For Owners With More Work Than Hours",
                highlight="More Work Than Hours",
                body="Orders to answer. Listings to fix. A website that no longer matches the business. Most of our "
                "services start with a list like that.\n\n"
                "We work with shops, startups, agencies, creators and institutions. Bring one problem or a whole "
                "backlog, and we will tell you plainly what we can take on.",
                button_label="About Wise Teck",
                button_url="/about/",
                button_style="purple",
                image=photo("17113ff15b2dd185"),
                image_alt="Team members discussing a digital project around laptops",
                divider_after="b",
            ),
            S(
                "home_ecosystem",
                [
                    I("Project-Based|Services", icon="fa-diagram-project", link_url="/engagement-models/#project"),
                    I("Managed|Monthly", icon="fa-rotate", link_url=MONTHLY),
                    I("Staff|Augmentation", icon="fa-user-plus", link_url="/staff-augmentation/"),
                ],
                anchor="engagement",
                motif="eco",
                eyebrow="Engagement Models",
                title="Buy a Result or Regular Help",
                highlight="Regular Help",
                center_small="Wise",
                center_big="Teck",
                center_url="/engagement-models/",
                list_title="Agreed before work starts",
                body="One project with a clear finish, or support that continues every month. You can start small and change later.",
                list_items="Deliverables and responsibilities\nPrice and billing\nReview and handover",
                button_label="Compare engagement models",
                button_url="/engagement-models/",
                divider_after="a",
            ),
            S(
                "projects",
                title="Try Our Work Before You Ask",
                lined=True,
                subtitle="Open a demo, click through it and picture your own business in its place.",
                item_label="View project",
                feed_limit=3,
                **ALL_WORK,
            ),
            S(
                "cards",
                cards(
                    (
                        "fa-file-signature",
                        "You Know the Price First",
                        "The work, the price and who does what are in writing before we begin.",
                    ),
                    (
                        "fa-user-check",
                        "One Person to Call",
                        "A Project Manager answers your questions and keeps the work moving.",
                    ),
                    (
                        "fa-clipboard-check",
                        "Checked Before You See It",
                        "We review each delivery against the list you approved.",
                    ),
                    (
                        "fa-box-archive",
                        "Yours to Keep Using",
                        "You get the agreed files, access details and instructions at handover.",
                    ),
                ),
                title="Why Work With Wise Teck",
                lined=True,
                columns=4,
                divider_after="b",
            ),
            faq(
                (
                    "What does Wise Teck do?",
                    "Wise Teck is a digital services team in Lahore, Pakistan. We provide [AI automation]"
                    "(/services/ai-automation/), [e-commerce and digital marketing](/services/e-commerce/), [video "
                    "editing](/services/video-editing/), [mobile application development](/services/mobile-app/) and "
                    "[website development](/services/website-development/).",
                ),
                (
                    "How much will my project cost?",
                    "It depends on the size of the work, the systems involved and your deadline. Send a short brief "
                    "through the [quote form](/contact/#quote) and we will reply with questions or a written quotation.",
                ),
                (
                    "Do you work with clients outside Pakistan?",
                    "Yes, we work remotely. Choose your currency in the quote form. Meeting times, working hours and the "
                    "payment method are agreed in your quotation.",
                ),
                (
                    "Can you look after things every month?",
                    "Yes. [Managed monthly services](/engagement-models/#monthly) reserve hours for your tasks, and you "
                    "receive a report of what was done.",
                ),
                (
                    "I am not technical. Is that a problem?",
                    "No. Describe the problem in your own words, in simple English. We will explain the options and "
                    "suggest where to start.",
                ),
                title="Before You Ask for a Quote",
            ),
            band(
                "What Would You Like Off Your List?",
                "Describe it in a few lines. We will come back with questions or a quote.",
            ),
        ],
    ),
    "services": (
        "Digital Services in Lahore, Pakistan & Worldwide | Wise Teck",
        "Compare Wise Teck's services: AI automation, e-commerce and digital marketing, video editing, mobile "
        "apps and websites.",
        [
            hero(
                "Services",
                "Pick the job. We will handle the digital side.",
                "the digital side.",
                "Sell online, save hours of typing, publish better videos or launch an app. Choose one service, or ask us "
                "to combine them into one plan.",
                "dc9316afc7511a2d",
                "Designers and developers working at a shared desk",
                button2_label="Engagement Models",
                button2_url="/engagement-models/",
                button2_icon="fa-handshake",
            ),
            S(
                "offers",
                item_group="service",
                title="Five Ways We Can Help",
                lined=True,
                columns=3,
                item_label="View service",
                divider_after="a",
            ),
            S(
                "offers",
                item_group="engagement",
                title="How Would You Like to Work?",
                lined=True,
                columns=3,
                item_label="See how it works",
            ),
            band(
                "Not Sure Which Service Fits?",
                "Leave the services empty in the form and describe the problem. We will suggest a starting point.",
            ),
        ],
    ),
    "services/e-commerce": (
        "E-Commerce & Digital Marketing Services | Wise Teck",
        "Shopify and online store support, product listings, catalogue clean-up, content and campaign reporting for sellers "
        "in Pakistan and worldwide.",
        service_page(
            "e-commerce",
            "E-Commerce & Digital Marketing",
            "An online store shoppers can trust and use",
            "trust and use",
            "Missing photos, mixed-up sizes and thin descriptions make shoppers hesitate. We set up stores, clean "
            "catalogues and keep listings current while you look after customers and stock.",
            "7aaf4e3b12967b95",
            "Two people reviewing product listings on a desktop screen",
            [
                (
                    "fa-tags",
                    "Listings That Answer Questions",
                    "Clear titles, descriptions, images and variants, so shoppers can see what they are buying.",
                ),
                (
                    "fa-store",
                    "A Store That Is Easy to Shop",
                    "Setup, collections, product pages and menus arranged around how customers browse.",
                ),
                (
                    "fa-boxes-stacked",
                    "A Catalogue You Can Rely On",
                    "Product research, stock data, bulk uploads and store reports, checked and organised.",
                ),
                (
                    "fa-bullhorn",
                    "Marketing Worth Measuring",
                    "Product content, ad creative briefs, on-page SEO basics and campaign reports in plain language.",
                ),
            ],
            "“We have 300 products, half have no proper photos and the sizes are wrong. Can you clean it up?”",
            [
                ("fa-clipboard-list", "Show Us", "Your store"),
                ("fa-ruler-combined", "Agree", "Sample & price"),
                ("fa-pen-to-square", "We Work", "In batches"),
                ("fa-circle-check", "You Check", "Then it is live"),
            ],
            "Start with a store review, a one-time listing project or monthly store support.\n\nAd spend, apps and "
            "platform subscriptions are quoted separately, so you can see where the money goes.",
            [
                "Updated listings or store pages",
                "Product files you can reuse",
                "A summary of every change",
                "Open issues listed clearly",
            ],
            [
                (
                    "Do you work with Shopify?",
                    "Yes, we support Shopify stores. Using another platform? Send the link and we will confirm what we can "
                    "do before quoting.",
                ),
                (
                    "How much does an online store cost in Pakistan?",
                    "The price depends on the number of products, the design, payment and delivery setup, and any apps you "
                    "need. Tell us those four things and we can quote.",
                ),
                (
                    "Can you take over a store someone else built?",
                    "Yes. We review the store and its access first, then list what needs fixing in order of importance.",
                ),
                (
                    "Can we start with something small?",
                    "Yes. Ask for a review of your catalogue, one batch of listings or a single store update. You see how we work before you plan anything bigger.",
                ),
                (
                    "Will this increase my sales?",
                    "Better listings remove reasons to leave, but price, demand, ad spend and delivery also decide sales. "
                    "We do not promise a sales figure.",
                ),
            ],
            ("Send Us Your Store Link", "Tell us what bothers you most about it. We will start there."),
        ),
    ),
    "services/ai-automation": (
        "AI Automation Services in Pakistan & Worldwide | Wise Teck",
        "AI chatbots, WhatsApp and CRM workflows, document processing and AI agents that take repeat work off your team. "
        "Request a quote.",
        service_page(
            "ai-automation",
            "AI Automation",
            "Let AI do the copying, sorting and chasing",
            "copying, sorting and chasing",
            "If your team types the same details twice, that work can probably be automated. We connect the tools you "
            "already use and leave the important decisions with your people.",
            "6c0ba16c74363533",
            "Analyst checking automated reports on two monitors",
            [
                (
                    "fa-gears",
                    "Enquiries That Route Themselves",
                    "New leads go from your form to your CRM and the right person, with a notification.",
                ),
                (
                    "fa-comments",
                    "Chatbots That Know Their Limits",
                    "AI assistants answer from information you approve and pass harder questions to a person.",
                ),
                (
                    "fa-file-lines",
                    "Less Typing From Documents",
                    "Details from invoices, forms and WhatsApp messages are read and placed where you need them.",
                ),
                (
                    "fa-chart-line",
                    "Someone Watching After Launch",
                    "We test, monitor and improve workflows when your tools or your process change.",
                ),
            ],
            "“Enquiries arrive by form and WhatsApp. Someone copies them into a sheet, and some get missed.”",
            [
                ("fa-map", "Map", "Today's steps"),
                ("fa-flask", "Prototype", "On test data"),
                ("fa-plug", "Connect", "Your tools"),
                ("fa-circle-check", "Launch", "Check & improve"),
            ],
            "Start with one repetitive task. Once it works, add the next one or keep a monthly list of "
            "improvements.\n\nAI usage, API and hosting charges are quoted separately from our work.",
            [
                "A working, tested workflow",
                "Rules for when a person steps in",
                "Test results you can read",
                "Instructions for your team",
            ],
            [
                (
                    "What can AI automation do for a small business?",
                    "It can record enquiries, send follow-ups, answer common questions, read invoices and prepare reports. "
                    "The best first choice is a task your team repeats daily with clear rules.",
                ),
                (
                    "How much does AI automation cost?",
                    "The quote depends on how many tools are connected, how many cases need handling and how often it "
                    "runs. Starting with one task keeps the first step small.",
                ),
                (
                    "Will it work with my CRM and WhatsApp?",
                    "Often, yes. It depends on the access your tools allow, so we check that before quoting.",
                ),
                (
                    "Can we start with something small?",
                    "Yes. We can map one process with you, then build a single workflow or a prototype for you to review. You decide the next step after seeing it.",
                ),
                (
                    "What happens when the AI is unsure?",
                    "We set rules that send unclear cases to a person. You decide which actions always need approval.",
                ),
            ],
            ("Which Task Would You Hand Over First?", "Tell us the steps your team repeats and the tools they use."),
            note="Planning your first automation? Read [how to automate routine work responsibly]"
            "(/blog/ai-automation-reshaping-everyday-it-work/).",
        ),
    ),
    "services/video-editing": (
        "Video Editing Services for Reels, YouTube & Ads | Wise Teck",
        "Reels, Shorts, YouTube, product and promo video editing with captions, clean audio and the right export for every "
        "platform.",
        service_page(
            "video-editing",
            "Video Editing",
            "Your footage, cut into videos people finish",
            "videos people finish",
            "Send the raw clips. We find the story, tighten the pace, clean the sound and add captions, so you can go "
            "back to filming or running the business.",
            "5ab3b48cdaa4dbba",
            "Video editor working on a timeline across several screens",
            [
                (
                    "fa-mobile-screen",
                    "Reels and Shorts",
                    "Vertical edits with an early hook, quick pacing and captions that work with the sound off.",
                ),
                (
                    "fa-clapperboard",
                    "YouTube and Long Videos",
                    "Interviews, lessons and talks trimmed of the pauses and kept easy to follow.",
                ),
                (
                    "fa-closed-captioning",
                    "Product and Promo Videos",
                    "Motion, music and brand colours that keep attention on what you sell.",
                ),
                (
                    "fa-crop-simple",
                    "One Shoot, Many Formats",
                    "Vertical, square and wide versions, exported for each place you post.",
                ),
            ],
            "“We filmed six products on a phone. We need a short video for each, in the same style.”",
            [
                ("fa-clipboard-list", "Send", "Clips & examples"),
                ("fa-scissors", "First Cut", "Story & pace"),
                ("fa-comment-dots", "Feedback", "Your changes"),
                ("fa-file-export", "Final", "Ready to post"),
            ],
            "Order one video to see how we work, or set up a monthly queue for regular posting.\n\nThe number of "
            "revisions, the delivery dates and any paid music or stock footage are agreed before we start.",
            [
                "Finished videos, ready to post",
                "Captions in your agreed style",
                "A version for each platform",
                "Licensed or approved assets only",
            ],
            [
                (
                    "Can you edit Instagram Reels, TikToks and YouTube Shorts?",
                    "Yes. Send your clips and a video you like, and we will quote for that style and length.",
                ),
                (
                    "Is phone footage good enough?",
                    "Usually. Good light and clear sound matter more than the camera. Send a sample and we will tell you "
                    "what is possible.",
                ),
                (
                    "How many changes can I ask for?",
                    "The quote states how many revisions are included. Extra changes are priced before we do them.",
                ),
                (
                    "Can we start with something small?",
                    "Yes. Order one paid trial edit or a small batch first. If the style suits you, we agree a regular schedule.",
                ),
                (
                    "Can you edit videos for us every month?",
                    "Yes. [Monthly packages](/engagement-models/#monthly) reserve editing hours for your content queue.",
                ),
            ],
            ("Have Footage Waiting?", "Share a link to your clips and a video whose style you like."),
        ),
    ),
    "services/mobile-app": (
        "Mobile Application Development Services | Wise Teck",
        "Mobile apps, prototypes, new features, integrations and maintenance, built in Lahore for businesses in Pakistan and "
        "worldwide.",
        service_page(
            "mobile-app",
            "Mobile Application Development",
            "Mobile apps your customers keep using",
            "keep using",
            "A customer should book, order or ask from their phone without calling for help. We design, build and maintain "
            "mobile apps around that moment.",
            "df2bda0d66ae9b44",
            "Developer writing code on three monitors",
            [
                (
                    "fa-mobile-screen-button",
                    "New Mobile Apps",
                    "From the first screen to a tested app, built in stages you can review.",
                ),
                (
                    "fa-hand-pointer",
                    "Clickable Prototypes",
                    "Tap through your idea on a phone before you pay for the full build.",
                ),
                (
                    "fa-calendar-check",
                    "Booking and Orders",
                    "Let customers pick a service, choose a time, pay and follow progress in the app.",
                ),
                (
                    "fa-code",
                    "Connected Systems",
                    "Link the app to your payments, calendar, CRM or the software you already use.",
                ),
                (
                    "fa-bell",
                    "Alerts and Chat",
                    "Keep customers informed with notifications, and let them message you inside the app.",
                ),
                (
                    "fa-screwdriver-wrench",
                    "Fixes and Maintenance",
                    "Updates, bug fixes, speed improvements and new features after launch.",
                ),
            ],
            "“Customers book by phone and we lose some. We want them to book in an app, linked to our calendar.”",
            [
                ("fa-magnifying-glass", "Discover", "Users & goals"),
                ("fa-pen-ruler", "Design", "See the screens"),
                ("fa-mobile-screen-button", "Build", "Test in stages"),
                ("fa-box-archive", "Launch", "Handover & guide"),
            ],
            "You see the screens before we build them, and you test the work before it goes live.\n\nHosting, licences, "
            "app store accounts and code ownership are settled in the agreement.",
            [
                "A tested app, prototype or feature",
                "The agreed code and files",
                "Clear handover instructions",
                "A support plan, if you want one",
            ],
            [
                (
                    "How much does a mobile app cost in Pakistan?",
                    "The price depends on the number of screens and on features such as login, payment, maps or chat. Tell us "
                    "what the app should do and name one you like, and we will quote for that.",
                ),
                (
                    "Can you build a complete mobile app?",
                    "We look at the features, security and timing first. Large apps are usually safer in stages, beginning "
                    "with a prototype you can test.",
                ),
                (
                    "Will it work on both Android and iPhone?",
                    "We can plan it for Android, iPhone or both. Your choice affects testing and price, so we agree it first.",
                ),
                (
                    "Can we start with something small?",
                    "Yes. Start with one feature, a bug fix or a simple booking or enquiry flow. It is quoted and delivered as its own project.",
                ),
                (
                    "Can you improve my current app?",
                    "Yes. We review it first and tell you whether a few fixes or a rebuild makes better sense.",
                ),
                (
                    "Who owns the code?",
                    "Ownership of code, design files and accounts is written into the agreement before work starts.",
                ),
            ],
            ("What Should Your App Do First?", "Describe the one task your customers should finish on their phone."),
            note="Working with a new supplier? Use our [access and handover checklist]"
            "(/blog/cybersecurity-basics-every-it-professional-should-master/).",
        ),
    ),
    "services/website-development": (
        "Website Development in Lahore, Pakistan | Wise Teck",
        "Business websites, landing pages, booking systems and web apps you can update yourself, built in Lahore for clients "
        "in Pakistan and worldwide.",
        service_page(
            "website-development",
            "Website Development",
            "Websites that earn their place",
            "earn their place",
            "A visitor should find the answer, book the slot or send the enquiry without calling for help. We design, build "
            "and maintain websites around that moment.",
            "a4f0c5a61f39b9e9",
            "Person working online at a desk",
            [
                (
                    "fa-globe",
                    "Websites That Bring Enquiries",
                    "Clear business sites and landing pages that load well on phones and make contact easy.",
                ),
                (
                    "fa-pen-to-square",
                    "Change It Yourself, Anytime",
                    "A dynamic website with its own admin panel. Update text, photos and prices from any browser.",
                ),
                (
                    "fa-calendar-check",
                    "Online Booking",
                    "Let customers choose a time or send a request, day or night.",
                ),
                (
                    "fa-code",
                    "Web Systems",
                    "Dashboards, stock, invoices and payments, linked to the software you already use.",
                ),
                (
                    "fa-magnifying-glass-chart",
                    "Ready for Google",
                    "Clear page titles, sensible structure and lighter pages, so search engines can read your site.",
                ),
                (
                    "fa-screwdriver-wrench",
                    "Fixes and Maintenance",
                    "Updates, bug fixes, speed improvements and new pages after launch.",
                ),
            ],
            "“Our website is old, and every small change means calling the developer. We want to update it ourselves.”",
            [
                ("fa-magnifying-glass", "Discover", "Users & goals"),
                ("fa-pen-ruler", "Design", "See the pages"),
                ("fa-laptop-code", "Build", "Test in stages"),
                ("fa-box-archive", "Launch", "Handover & guide"),
            ],
            "You see the pages before we build them, and you test the site before it goes live.\n\nHosting, domain, licences "
            "and code ownership are settled in the agreement.",
            [
                "A tested website or web system",
                "The agreed code and files",
                "An admin panel you can use yourself",
                "A support plan, if you want one",
            ],
            [
                (
                    "How much does a website cost in Pakistan?",
                    "The price depends on the number of pages, the design, and features such as booking, payment or login. "
                    "Send a site you like and the pages you need, and we will quote for that.",
                ),
                (
                    "Can I update the website myself?",
                    "Yes, if we build it as a dynamic website. You sign in to an admin panel from a phone or laptop, change "
                    "the text or photos and publish.",
                ),
                (
                    "Can you improve my current website?",
                    "Yes. We review it first and tell you whether a few fixes or a rebuild makes better sense.",
                ),
                (
                    "Can we start with something small?",
                    "Yes. Start with one page, one fix or one new feature. It is quoted and delivered as its own project.",
                ),
                (
                    "Do I need a website or a mobile app?",
                    "A website suits people who find you once through search or a link. An app suits customers who come back "
                    "often. Tell us how people buy from you, and we will suggest where to start.",
                ),
            ],
            ("What Should Your Site Do Next?", "Share your current link, or a site you admire, and what is missing."),
            note="Working with a new supplier? Use our [access and handover checklist]"
            "(/blog/cybersecurity-basics-every-it-professional-should-master/).",
        ),
    ),
    "engagement-models": (
        "Project Work & Monthly Digital Support | Wise Teck",
        "Compare one-time projects with managed monthly support of 20, 40 or 80 hours, and choose the way of working that fits "
        "your business.",
        [
            hero(
                "Engagement Models",
                "One project, or help every month",
                "help every month",
                "Need one thing finished? Choose a project. Does the work keep coming? Reserve monthly hours. Either way, you "
                "approve the price before we start.",
                "392e716c3ec21fa1",
                "Team member at a laptop in a shared office",
                button_url=QUOTE,
                button2_label="Monthly Support",
                button2_url="#monthly",
                button2_icon="fa-rotate",
            ),
            S(
                "table",
                [
                    I(
                        "Project-based services",
                        bullets="We manage it and deliver the finished result.\nOne project price.\nA website, a batch of videos or one automation.",
                        link_url="/engagement-models/#project",
                    ),
                    I(
                        "Managed monthly services",
                        bullets="We manage your task list and report progress.\nA monthly price.\n"
                        "Store updates, regular videos and ongoing fixes.",
                        link_url=MONTHLY,
                    ),
                    I(
                        "Staff augmentation",
                        bullets="You set the priorities; we coordinate the arrangement.\n"
                        "A monthly price per person.\nAdding skills to a team you already run.",
                        link_url="/staff-augmentation/",
                    ),
                ],
                anchor="project",
                title="Which One Fits You?",
                lined=True,
                list_items="Model\nWho runs the work\nHow you pay\nGood for",
                note="Your quote confirms the price and our availability.",
                divider_after="a",
            ),
            S(
                "steps",
                [
                    I("Discover", icon="fa-magnifying-glass", text="Business need"),
                    I("Agree", icon="fa-file-signature", text="Scope & quote"),
                    I("Deliver", icon="fa-laptop-code", text="Approved work"),
                    I("Review", icon="fa-clipboard-check", text="QA & feedback"),
                    I("Handover", icon="fa-box-archive", text="Accept or renew"),
                ],
                title="From First Message to Handover",
                lined=True,
                item_label="Step",
                divider_after="b",
            ),
            S(
                "split",
                anchor="monthly",
                eyebrow="Managed Monthly Services",
                title="A Digital Team, by the Month",
                highlight="by the Month",
                body="Some work never finishes: new products, new videos, small fixes, one more report. Reserve hours each "
                "month, send us the list and we work through it in your order of priority.\n\n"
                "You receive a progress report. Subscriptions, stock assets, hosting, API fees and major new work are "
                "quoted separately.",
                button_label="Request a Monthly Quote",
                button_url=quote(engagement="monthly"),
                visual="checklist",
                list_title="Confirmed in your quote",
                list_items="Working hours and time zone\nTurnaround and priorities\nBilling date and validity\n"
                "Unused hours and approval for extra hours\nRenewal and cancellation",
            ),
            S(
                "steps",
                [
                    I("Agree Scope", icon="fa-file-signature", text="Hours & rate"),
                    I("Work Monthly", icon="fa-list-check", text="Priority queue"),
                    I("Review & Renew", icon="fa-rotate", text="Report & next plan"),
                ],
                title="How a Month Works",
                lined=True,
                item_label="Step",
                divider_after="a",
            ),
            S(
                "table",
                [
                    I(
                        "E-Commerce & Digital Marketing",
                        bullets="Listing corrections; catalogue checks\nCatalogue batches, store updates, campaign and "
                        "content support\nA larger list of store work, in your order of priority",
                    ),
                    I(
                        "AI Automation",
                        bullets="Workflow checks, small fixes\nWorkflow development, integration and maintenance\n"
                        "Several workflows, with monitoring and test results",
                    ),
                    I(
                        "Video Editing",
                        bullets="Short clips, basic edits and captions\nRecurring content edits and export formats\n"
                        "A larger video queue, reviewed with you",
                    ),
                    I(
                        "Mobile Application Development",
                        bullets="Small updates, fixes and checks\nFeatures, integrations and maintenance\n"
                        "Larger improvements, tested before release",
                    ),
                    I(
                        "Website Development",
                        bullets="Text, photo and page updates\nNew pages, features and speed fixes\n"
                        "Larger improvements, checks and reporting",
                    ),
                ],
                title="Monthly Packages: 20, 40 or 80 Hours",
                lined=True,
                subtitle="Start with the hours you need now. Your quote confirms the price and the exact tasks.",
                list_items="Service area\nStarter / 20 h\nGrowth / 40 h\nScale / 80 h",
                note="Need a different number of hours? [Ask for a custom monthly quote](/contact/?engagement=monthly#quote).",
            ),
            S(
                "split",
                show_when="staff-augmentation",
                eyebrow="Staff Augmentation",
                title="Need a Person on Your Team?",
                body="Monthly packages share our team's hours. If you need someone working in your team on a set schedule, "
                "staff augmentation gives you a part-time or full-time person for an agreed role.",
                button_label="Staff Augmentation",
                button_url="/staff-augmentation/",
                button_style="purple",
            ),
            band("Not Sure How Many Hours?", "List the tasks you repeat each month. We will suggest a starting size."),
        ],
    ),
    "staff-augmentation": (
        "IT Staff Augmentation From Pakistan | Wise Teck",
        "Add a part-time or full-time developer, AI automation specialist, video editor or e-commerce assistant from Pakistan "
        "to your team.",
        [
            hero(
                "Staff Augmentation",
                "Add the skill your team is missing",
                "your team is missing",
                "A developer, an automation specialist, a video editor or a store assistant, part-time or full-time. They "
                "work on your priorities, and we coordinate the arrangement from Lahore.",
                "69c58a1710ee0e81",
                "Designer working on a large monitor",
                parent=["Engagement Models | /engagement-models/"],
                button_label="Discuss a Resource",
                button_url=quote(engagement="staff-augmentation"),
            ),
            S(
                "table",
                [
                    I(
                        "AI Automation",
                        bullets="Build workflows, connect tools, test results and keep automations running.",
                    ),
                    I(
                        "E-Commerce & Digital Marketing",
                        bullets="Manage listings and store updates, write product content and support campaigns.",
                    ),
                    I(
                        "Video Editing",
                        bullets="Edit regular content, add captions and prepare exports for each platform.",
                    ),
                    I(
                        "Mobile Application Development",
                        bullets="Build app features, fix bugs, connect systems and maintain your app.",
                    ),
                    I(
                        "Website Development",
                        bullets="Build pages and features, fix problems and keep your site up to date.",
                    ),
                ],
                title="Roles You Can Add",
                lined=True,
                list_items="Skill\nWhat they can do for you",
                note="Part-time and full-time monthly schedules, subject to availability. Hours, tools, access, reporting and "
                "handover are written into the agreement.",
                divider_after="a",
            ),
            S(
                "steps",
                [
                    I("Define Role", icon="fa-clipboard-list", text="Skills & hours"),
                    I("Confirm Resource", icon="fa-user-check", text="Fit & access"),
                    I("Coordinate", icon="fa-people-arrows", text="Work & review"),
                ],
                title="How It Works",
                lined=True,
                item_label="Step",
                divider_after="b",
            ),
            faq(
                (
                    "What is staff augmentation?",
                    "You add an outside specialist to your own team for an agreed role and period. You set the priorities "
                    "without hiring a permanent employee.",
                ),
                (
                    "How much does it cost to hire through Wise Teck?",
                    "You receive a monthly quote based on the role, experience, hours and availability.",
                ),
                (
                    "Can they work in my time zone?",
                    "Tell us the hours you need covered. We confirm the overlap before you commit.",
                ),
                (
                    "Who directs their work?",
                    "You set the task priorities. Wise Teck coordinates the arrangement, and the reporting and oversight are written into the contract.",
                ),
                (
                    "What if the person is not the right fit?",
                    "Replacement, notice and handover terms are agreed in writing before the work begins.",
                ),
                title="Questions Clients Ask",
            ),
            band(
                "Who Does Your Team Need Next?",
                "Tell us the role, the weekly hours and the tools you use.",
                url=quote(engagement="staff-augmentation"),
            ),
        ],
    ),
    "portfolio": (
        "Portfolio & Project Examples | Wise Teck",
        "Live demos, prototypes and video edits by Wise Teck: AI automation, e-commerce, mobile apps, websites and video editing.",
        [
            hero(
                "Portfolio",
                "See what we can build for you",
                "build for you",
                "Open a live demo, watch an edit or click through a prototype. Each example explains the problem it solves, "
                "how we approached it and what you can try yourself.",
                "e7185e965ca0e899",
                "Designer reviewing artwork on a monitor",
            ),
            S(
                "projects",
                title="Our Work",
                lined=True,
                subtitle="Pick a tab to see only that kind of work.",
                feed_limit=30,
                sub_title="More Projects",
                item_label="View project",
                list_title="All projects",
                list_items="The Problem\nAgreed Scope\nWhat We Built\nBuilt With\nOur Contribution\nWhat You Get\nResults\nGood to Know",
            ),
            band("Want Something Like This?", "Tell us which example caught your eye and what you would change."),
        ],
    ),
    "about": (
        "About Wise Teck | Digital Services Team in Lahore",
        "Meet Wise Teck, a Lahore team for AI automation, e-commerce, video, mobile apps and websites, working with businesses in Pakistan "
        "and worldwide.",
        [
            hero(
                "About",
                "Our team behind your digital work",
                "your digital work",
                "Wise Teck brings developers, automation builders, store specialists and video editors under one roof, so "
                "you explain your business once.",
                "17113ff15b2dd185",
                "Team members discussing a digital project around laptops",
                button_label="Discuss Your Project",
                button2_label="Explore Our Services",
                button2_url="/services/",
                button2_icon="fa-arrow-right",
            ),
            S(
                "split",
                eyebrow="Who We Are",
                title="Good Digital Work, Without the Runaround",
                highlight="Without the Runaround",
                body="A store owner often ends up managing a web developer, a video editor and a marketer who never speak to "
                "each other. We bring that work to one team.\n\n"
                "You agree the result and the price, speak to one Project Manager and see the work checked before it "
                "reaches you. If a request is outside what we do well, we will tell you.",
                visual="quote",
                quote_text="Deliver practical digital solutions that meet agreed business needs, through responsible "
                "project management and quality checks.",
                quote_author="Our mission",
                quote_role="Wise Teck",
                quote_icon="fa-bullseye",
                divider_after="a",
            ),
            S(
                "split",
                eyebrow="Our Purpose",
                title="Work That Also Builds Livelihoods",
                highlight="Builds Livelihoods",
                body="Wise Teck operates under the Self-Earning Department of WISE Self-Earning Village, an initiative of "
                "WISE Education Society, which helps people earn from professional skills.\n\n"
                "Your project is led by a Project Manager and checked by reviewers. If supervised contributors will "
                "take part, we agree that with you first.",
                visual="photo",
                image=photo("dc9316afc7511a2d"),
                image_alt="Designers and developers working at a shared desk",
                image_side="left",
                divider_after="b",
            ),
            S(
                "offers",
                item_group="service",
                title="What We Do",
                lined=True,
                columns=3,
                item_label="View service",
            ),
            S(
                "split",
                anchor="ceo",
                eyebrow="Our Chief Executive",
                title="Led by Prof. Hamda Tariq",
                highlight="Prof. Hamda Tariq",
                body="Prof. Hamda Tariq is the Chief Executive of Wise Teck. An educationist and co-founder of WISE "
                "Education Society, she has worked since 1991 to help young people earn from practical skills.\n\n"
                "She started the WISE Self-Earning Village so that students could earn while they study. Wise Teck is "
                "part of that work: a team that delivers real digital projects for businesses.",
                visual="photo",
                image="seed/team/hamda-tariq.jpg",
                image_alt="Prof. Hamda Tariq, Chief Executive of Wise Teck, at her desk",
            ),
            S(
                "team",
                title="Meet the Team",
                subtitle="The people behind the work at Wise Teck.",
            ),
            band("Tell Us About Your Business", "What do you sell, and what is holding it back online?"),
        ],
    ),
    "contact": (
        "Contact Wise Teck | Request a Project Quote",
        "Tell Wise Teck about your website, app, store, automation or video project. Write, call or WhatsApp our Lahore team for a "
        "quote.",
        [
            hero(
                "Contact",
                "Tell us what you need done",
                "need done",
                "A few plain sentences are enough. We will read your brief, ask about anything unclear and reply with the next "
                "step. Nothing starts until you approve the price.",
                "a4f0c5a61f39b9e9",
                "Person on a video call at a desk",
                button_label="Send a Brief",
                button_url="#quote",
                button_icon="fa-arrow-down",
            ),
            S(
                "quote_form",
                [
                    I("Call", icon="fa-phone", text="{phone}"),
                    I("WhatsApp", icon="fa-whatsapp", text="{whatsapp}"),
                    I("Email", icon="fa-envelope", text="{email}"),
                    I("Visit", icon="fa-location-dot", text="{address}"),
                    I(
                        "What happens next",
                        icon="fa-list-check",
                        text="We read your brief, ask about anything unclear, then send a written quote with the work, the "
                        "price and the timing. You decide whether to go ahead.",
                    ),
                    I(
                        "Agencies and outsourcing",
                        icon="fa-handshake",
                        text="For collaborations, choose “Partnership” in the form.",
                    ),
                ],
                anchor="quote",
                form_title="Request a Quote",
                form_fields="Your name | Full name\nOrganisation | Optional\nEmail | you@example.com\n"
                "Phone / WhatsApp | +92 ...\nBest way to reply | Email, phone or WhatsApp\n"
                "Services needed | leave empty if you would like help choosing\nHow would you like to work? | Not sure yet\n"
                "Your brief | The objective, the result you need and any links. Please do not send passwords or "
                "confidential files.\nTiming | Optional\nBudget and currency | Optional",
                list_items="Partnership",
                body="I have read the [privacy notice](/privacy/) and agree that Wise Teck may contact me about this "
                "enquiry.",
                button_label="Send Project Brief",
            ),
        ],
    ),
    "privacy": (
        "Privacy Policy | Wise Teck",
        "Information about how Wise Teck handles project and business enquiries.",
        [
            hero(
                "Privacy",
                "Privacy Policy",
                "Policy",
                "How we handle project and business enquiries.",
                "",
                "",
                visual="",
                button_label="",
            ),
            S(
                "split",
                title="Your Information",
                body="When you send an enquiry, we request contact details and a description of the work. We use the "
                "information to review your request, respond and maintain an enquiry record.\n\n"
                "Do not send passwords, payment credentials or confidential records through public forms.",
                spacing="tight",
                visual="checklist",
                list_title="What the form asks for",
                list_items="Your name and one way to reply\nYour organisation (optional)\nThe services you need\n"
                "Your brief, timing and budget",
            ),
            S(
                "cards",
                cards(
                    (
                        "fa-folder-open",
                        "Project Information",
                        "We agree appropriate sharing and access arrangements for project materials separately.",
                    ),
                    ("fa-images", "Published Examples", "Published examples require permission."),
                    (
                        "fa-user-shield",
                        "Your Choices",
                        "Contact Wise Teck for privacy questions or corrections. Use the [contact page](/contact/).",
                    ),
                    (
                        "fa-arrow-up-right-from-square",
                        "Other Websites",
                        "External profiles and linked services have their own notices.",
                    ),
                ),
                title="Project Information and Privacy Choices",
                lined=True,
                columns=2,
            ),
        ],
    ),
    "blog": (
        "Digital Business Tips & Guides | Wise Teck",
        "Practical guides for business owners on AI automation, online stores, video content and working safely with a digital supplier.",
        [
            hero(
                "Insights",
                "Useful advice before you spend",
                "before you spend",
                "Short, practical guides to automation, online stores, video and working safely with a digital supplier.",
                "950c530c2f6aa341",
                "Person taking notes beside a laptop",
                button_label="Explore Our Services",
                button_url="/services/",
            ),
            S("blog_list", title="Latest Articles", lined=True, item_label="Read article", sub_title="More Insights"),
            band("Have a Question We Have Not Answered?", "Ask us about your own project."),
        ],
    ),
}

# name, code, kind, icon, address, shown, text
OFFERS = [
    ("E-Commerce & Digital Marketing", "e-commerce", "service", "fa-cart-shopping", SHOP, True,
     "Set up, clean up or grow your online store, from listings to campaigns."),
    ("AI Automation", "ai-automation", "service", "fa-robot", AI, True,
     "Hand repeat work to chatbots and workflows that connect your tools."),
    ("Video Editing", "video-editing", "service", "fa-film", VIDEO, True,
     "Turn raw clips into reels, product videos and YouTube edits."),
    ("Mobile Application Development", "mobile-app", "service", "fa-mobile-screen-button", MOBILE, True,
     "Launch an app your customers enjoy using, or improve the one you have."),
    ("Website Development", "website-development", "service", "fa-laptop-code", SITES, True,
     "Get a website that brings enquiries and that you can update yourself."),
    ("Project-Based Services", "project", "engagement", "fa-diagram-project", "/engagement-models/#project", True,
     "One finished result for one agreed price."),
    ("Managed Monthly Services", "monthly", "engagement", "fa-rotate", MONTHLY, True,
     "Reserved hours each month for the work that keeps coming."),
    ("Staff Augmentation", "staff-augmentation", "engagement", "fa-user-plus", "/staff-augmentation/", True,
     "Add a part-time or full-time specialist to your own team."),
]  # fmt: skip

NAV = [
    ("Home", "/", []),
    (
        "Services",
        "#",
        [
            ("All Services", "/services/"),
            ("E-Commerce & Digital Marketing", SHOP),
            ("AI Automation", AI),
            ("Video Editing", VIDEO),
            ("Mobile Application Development", MOBILE),
            ("Website Development", SITES),
        ],
    ),
    (
        "Engagement Models",
        "#",
        [
            ("Compare Models", "/engagement-models/"),
            ("Managed Monthly Services", MONTHLY),
            ("Staff Augmentation", "/staff-augmentation/"),
        ],
    ),
    ("Portfolio", "/portfolio/", []),
    ("About", "/about/", []),
    ("Insights", "/blog/", []),
    ("Contact", "/contact/", []),
]
FOOTER = [
    ("Services", NAV[1][2][1:]),
    (
        "Company",
        [
            ("About Wise Teck", "/about/"),
            ("Engagement Models", "/engagement-models/"),
            ("Staff Augmentation", "/staff-augmentation/"),
            ("Portfolio", "/portfolio/"),
            ("Insights", "/blog/"),
            ("Contact", "/contact/"),
            ("Privacy Policy", "/privacy/"),
        ],
    ),
]
MOVED = {"corporate-services": "/services/", "earning-blocks": "/services/"}

SETTINGS = {
    "site_name": "WISE TECK",
    "seo_name": "Wise Teck",
    "org_type": "Organization",
    "phone": "+92 321 1912662",
    "email": "wiseteck48@gmail.com",
    "topbar_text": "",
    "registration": "",
    "apply_label": "Request a Quote",
    "apply_url": QUOTE,
    "footer_text": "Websites, apps, stores, AI automation and video from Lahore. Wise Teck operates under the Self-Earning Department of WISE "
    "Self-Earning Village, an initiative of WISE Education Society.",
    "footer_contact_title": "Contact",
    "copyright": "© 2027 Wise Teck. All rights reserved.",
    "meta_description": "Wise Teck is a digital services team in Lahore, Pakistan. It builds websites, mobile apps, online stores, AI "
    "automation and videos for businesses in Pakistan and worldwide.",
    "trend_keywords": "AI automation services, video editing services, mobile app development Lahore, website development Lahore",
    "contact_success": "Brief received. Your enquiry reference is {ref}. We will review it and contact you.",
    "contact_error": "Brief not sent. Please check the highlighted fields and try again.",
    "ack_subject": "We received your brief ({ref})",
    "ack_body": "Hello {name},\n\nThank you for contacting Wise Teck. We received your brief. Your enquiry reference is "
    "{ref}.\n\nWe will review the requirements and contact you about the next step. Please do not send passwords or "
    "confidential files by email.\n\nWise Teck",
}
DEAD_EMAIL = "info@wise-teck.org"  # that domain does not exist, so mail to it is lost

ARTICLES = {
    "ai-automation-reshaping-everyday-it-work": {
        "title": "How to Automate Routine Work Responsibly",
        "category": "AI Automation",
        "short_description": "How businesses can map a workflow, test exceptions and review results before adopting AI "
        "automation.",
        "content": """<p>Start with a repeatable task rather than trying to automate every activity. For example, an agency receiving web enquiries needs them recorded, assigned to the right person and acknowledged. A scoped workflow can accept a valid enquiry, check it for missing information, create a task and route uncertain items for review.</p>
<h2>Before you automate</h2>
<ul><li>Define the allowed inputs and the expected results.</li><li>List the actions the workflow may take.</li><li>Name the person who approves uncertain cases.</li></ul>
<h2>Test the exceptions</h2>
<p>Test missing and duplicate inputs, incorrect formats, failed integrations and restart behaviour. Use approved or fictional test data.</p>
<h2>An example test</h2>
<ul><li><strong>Valid brief:</strong> creates one task.</li><li><strong>Missing contact details:</strong> goes to a person for review.</li><li><strong>Duplicate:</strong> creates no second task.</li></ul>
<h2>Measure before claiming savings</h2>
<p>Compare accepted outputs, correction effort, error rate and time spent. Decide how to measure success before launch. The <a href="https://www.nist.gov/itl/ai-risk-management-framework" rel="noopener" target="_blank">NIST AI Risk Management Framework</a> gives broader guidance on risk and oversight.</p>
<p>Planning a workflow? See our <a href="/services/ai-automation/">AI automation service</a> or <a href="/contact/?service=ai-automation#quote">discuss an AI automation requirement</a>.</p>""",
    },
    "cybersecurity-basics-every-it-professional-should-master": {
        "title": "Cybersecurity Basics for Digital Projects",
        "category": "Delivery and Support",
        "short_description": "A practical account-access, project-data and handover checklist for digital delivery.",
        "content": """<p>Before a supplier begins an app, store or automation task, agree who needs access, what they may change and what information can be shared.</p>
<h2>During the project</h2>
<ul><li>Use unique accounts, never a shared login.</li><li>Give limited permissions: only what the task needs.</li><li>Turn on multi-factor authentication where it is supported.</li><li>Keep passwords, API keys and private records out of project examples and screenshots.</li></ul>
<h2>At handover</h2>
<p>Confirm ownership of files and accounts, remove temporary access, list known issues, document recovery steps and identify a contact for concerns.</p>
<h2>Handover checklist</h2>
<ul><li>Account owner confirmed</li><li>Permitted roles reviewed</li><li>Multi-factor authentication on</li><li>Recovery contact named</li><li>Temporary access removed</li><li>Backup and recovery procedure documented</li></ul>
<p>This is a practical delivery checklist, not a security guarantee. For more on protecting accounts, see <a href="https://www.cisa.gov/secure-our-world" rel="noopener" target="_blank">CISA's account security guidance</a>.</p>
<p>Starting a build? See our <a href="/services/mobile-app/">mobile application development service</a> or <a href="/contact/?service=mobile-app#quote">discuss your project</a>.</p>""",
    },
}


# Name, title, photo (media/seed/team/). Block heads as in WISETECK-01 V9 (page 6), Salman Akbar's title from the owner.
# No photo = a dark placeholder.
TEAM = [
    ("Salman Akbar", "Head of Earning and Business Development", ""),
    ("Wasif Maqsood", "Head of AI", "wasif-maqsood.jpg"),
    ("Hamid Amin", "Head of E-Commerce & Digital Marketing", "hamid-amin.jpg"),
    ("Muhammad Asif", "Head of Video Production", "muhammad-asif.jpg"),
    ("Hamza Arif", "Developer", "hamza_junior_developer.jpeg"),
    ("Muhammad Abdul Rehman", "Developer", "abdul-rehman-gujjar.jpg"),
]


class Command(BaseCommand):
    help = "Build Wise Teck's commercial website (WISETECK-01 V8): pages, offers, menus, settings, redirects."

    def add_arguments(self, parser):
        parser.add_argument("--yes", action="store_true", help="Confirm: rewrites pages, menus and settings.")

    def handle(self, *args, yes=False, **options):
        if not yes:
            raise CommandError("This rewrites pages, menus and settings (old versions stay in history). Add --yes.")
        with transaction.atomic():
            self.settings()
            self.offers()
            self.team()
            for slug, spec in PAGES.items():
                self.page(slug, *spec)
            self.articles()
            self.moved()
            self.menus()
        cache.clear()  # the sitemap and llms.txt are cached
        self.stdout.write(self.style.SUCCESS(f"Commercial website built: {len(PAGES)} pages."))

    def settings(self):
        site = SiteSettings.load()
        versioning.record(site, REASON)
        for name, value in SETTINGS.items():
            setattr(site, name, value)
        if site.email.strip().lower() == DEAD_EMAIL:
            site.email = ""
        site.notify_email = ", ".join(
            a.strip() for a in site.notify_email.split(",") if a.strip() and a.strip().lower() != DEAD_EMAIL
        )
        site.save()

    def offers(self):
        codes = [row[1] for row in OFFERS]
        Service.objects.exclude(code__in=codes).update(is_active=False)  # the old list: kept, not shown
        if not Service.objects.filter(code="mobile-app").exists():  # its name before specification V9
            Service.objects.filter(code="web-mobile").update(code="mobile-app")
        for n, (name, code, kind, icon, url, shown, text) in enumerate(OFFERS, 1):
            values = {"name": name, "kind": kind, "icon": icon, "link_url": url, "short_description": text}
            values["form_name"] = ""
            Service.objects.update_or_create(
                code=code, defaults={**values, "display_order": n * 10, "is_active": shown}
            )

    def team(self):
        TeamMember.objects.filter(name="Waseem Maqsood").update(name="Wasif Maqsood")  # misspelt in the seed
        TeamMember.objects.exclude(name__in=[row[0] for row in TEAM]).update(is_active=False)  # kept, not shown
        for n, (name, title, image) in enumerate(TEAM, 1):
            values = {"designation": title, "short_description": "", "service": "", "display_order": n * 10}
            member = TeamMember.objects.filter(name=name).first() or TeamMember(name=name)
            for field, value in values.items():
                setattr(member, field, value)
            if image:  # without one, a photo uploaded in the admin stays
                member.image = f"seed/team/{image}"
            member.is_active = True
            member.save()

    def page(self, slug, title, description, sections):
        page = Page.objects.live().filter(slug=slug).first()
        if page:
            versioning.record(page, REASON)
            page.sections.all().delete()
        else:
            page = Page(slug=slug)
        page.title, page.meta_description, page.is_active, page.noindex = title, description, True, False
        page.share_title = page.share_description = page.canonical_url = ""
        page.save()
        Redirect.objects.filter(old_path=page.get_absolute_url()).delete()  # the address is a real page now
        for n, spec in enumerate(sections, 1):
            spec = dict(spec)
            items = spec.pop("items")
            section = Section.objects.create(page=page, order=n * 10, **spec)
            for k, item in enumerate(items, 1):
                Item.objects.create(section=section, order=k * 10, **item)

    def articles(self):
        for slug, values in ARTICLES.items():
            post = BlogPost.objects.filter(slug=slug).first()
            if post is None:
                self.stdout.write(f"Article not found, skipped: {slug}")
                continue
            versioning.record(post, REASON)
            for name, value in values.items():
                setattr(post, name, value)
            post.author = "Wise Teck"
            post.save()

    def moved(self):
        for slug, target in MOVED.items():
            old = f"/{slug}/"
            page = Page.objects.live().filter(slug=slug).first()
            if page and page.is_active:
                versioning.record(page, REASON)
                page.is_active = False
                page.save()
            Redirect.objects.filter(new_path__startswith=old).update(new_path=target)  # no redirect chains
            Redirect.objects.update_or_create(
                old_path=old, defaults={"new_path": target, "permanent": True, "is_active": True}
            )

    def menus(self):
        NavItem.objects.all().delete()
        for n, (label, url, children) in enumerate(NAV):
            parent = NavItem.objects.create(label=label, url=url, order=n * 10)
            for k, (child, child_url) in enumerate(children):
                NavItem.objects.create(label=child, url=child_url, parent=parent, order=k * 10)
        for column in FooterColumn.objects.all():
            versioning.record(column, REASON)
        FooterColumn.objects.all().delete()
        for n, (title, links) in enumerate(FOOTER):
            column = FooterColumn.objects.create(title=title, order=n * 10)
            for k, (label, url) in enumerate(links):
                FooterLink.objects.create(column=column, label=label, url=url, order=k * 10)
