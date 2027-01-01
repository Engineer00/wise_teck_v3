"""Turn the site into Wise Teck's commercial website: WISETECK-01 "Website Content & Architecture", version 8
(1 January 2027). Thirteen pages: home, services + four service pages, engagement models, staff augmentation,
portfolio, about, contact, privacy and insights.

Kept from the specification's approval rules:
  * Staff augmentation is switched off until management approves it: Content → Services → Staff Augmentation → Show.
    Its page, menu link, cards, quote option and the staffing wording then appear by themselves.
  * /portfolio/ stays hidden until the first reviewed project is published (Content → Portfolio).
  * The 20 / 40 / 80 hour packages are entered but hidden (Engagement Models → "Monthly packages").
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
)

QUOTE = "/contact/#quote"
REASON = "Before the commercial website (V8)"
AI, SHOP, VIDEO, WEB = (f"/services/{s}/" for s in ("ai-automation", "e-commerce", "video-editing", "web-mobile"))
MONTHLY = "/engagement-models/#monthly"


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


def hero(name, title, highlight, text, image, alt, parent=(), **fields):
    crumbs = "\n".join(["Home | /", *parent, name])
    base = {
        "eyebrow": name.upper(),
        "button_label": "Request a Quote",
        "button_url": QUOTE,
        "visual": "photo",
        "image": photo(image) if image else "",
        "image_alt": alt,
    }
    return S("page_hero", title=title, highlight=highlight, subtitle=text, crumbs=crumbs, **{**base, **fields})


def service_page(code, name, title, highlight, lead, image, alt, outcomes, brief, flow, deliver, questions, note=""):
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
            title="Services and Outcomes",
            lined=True,
            columns=2,
            divider_after="a",
            note=note,
        ),
        S(
            "steps",
            [I(t, icon=i, text=x) for i, t, x in flow],
            title="How We Deliver",
            lined=True,
            item_label="Step",
            note=f"**Typical brief:** {brief}",
            divider_after="b",
        ),
        S(
            "split",
            eyebrow="Deliverables and Engagement",
            title="What You Receive",
            body=deliver,
            button_label="Compare Engagement Models",
            button_url="/engagement-models/",
            button_style="purple",
            visual="checklist",
            list_title="Agreed before work starts",
            list_items="Scope and deliverables\nIncluded revisions\nResponsible contact\nPrice and third-party costs\n"
            "Review and handover",
        ),
        faq(*questions, divider_after="a"),
        band("Discuss Your Requirements", "Tell us the result you need. We assess scope before quoting.", url=url),
    ]


HOME_HERO = {
    "eyebrow": "WISE TECK · LAHORE, PAKISTAN",
    "button_label": "Request a Quote",
    "button_url": QUOTE,
    "button2_label": "Explore Services",
    "button2_url": "/services/",
    "button2_icon": "fa-arrow-right",
}
HERO_TAGS = [
    I("AI Automation", icon="fa-robot", group="tags", link_url=AI),
    I("E-Commerce &|Digital Marketing", icon="fa-cart-shopping", group="tags", link_url=SHOP),
    I("Web & Mobile|Development", icon="fa-laptop-code", group="tags", link_url=WEB),
    I("Video Editing", icon="fa-film", group="tags", link_url=VIDEO),
]

PAGES = {
    "home": (
        "Wise Teck | Digital Services for Businesses",
        "AI automation, e-commerce, video editing and web & mobile development. Request a project quote or discuss "
        "ongoing technical support.",
        [
            S(
                "home_hero",
                HERO_TAGS,
                show_when="staff-augmentation",
                title="Digital services. Flexible technical teams.",
                highlight="Flexible technical teams.",
                subtitle="Wise Teck helps businesses and agencies in Lahore, Pakistan and remotely with digital projects "
                "and ongoing support: stores, automation, videos, websites and apps.",
                **HOME_HERO,
            ),
            S(
                "home_hero",
                HERO_TAGS,
                show_when="!staff-augmentation",
                title="Digital services for businesses",
                highlight="for businesses",
                subtitle="Wise Teck helps businesses and agencies in Lahore, Pakistan and remotely with digital projects "
                "and ongoing support: stores, automation, videos, websites and apps.",
                **HOME_HERO,
            ),
            S(
                "offers",
                anchor="services",
                motif="services",
                title="What We Can Help With",
                lined=True,
                subtitle="Four service areas, delivered as a defined project or as ongoing support.",
                item_label="View service",
                divider_after="a",
            ),
            S(
                "home_about",
                anchor="who-we-serve",
                eyebrow="Who We Serve",
                title="Built Around What Your Business Needs",
                highlight="Your Business",
                body="We work with businesses, startups, online retailers, agencies, creators and institutions.\n\n"
                "Start with a specific result or a recurring task. We assess the scope and our availability before "
                "preparing a quotation.",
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
                title="Choose How to Work With Us",
                highlight="Work With Us",
                center_small="Wise",
                center_big="Teck",
                center_url="/engagement-models/",
                list_title="Agreed before work starts",
                body="Choose the arrangement that fits your work, budget and team.",
                list_items="Deliverables and responsibilities\nPrice and billing\nReview and handover",
                button_label="Compare engagement models",
                button_url="/engagement-models/",
                divider_after="a",
            ),
            S(
                "projects",
                title="Selected Work",
                lined=True,
                subtitle="Reviewed projects and demonstrations.",
                item_label="View project",
                feed_limit=3,
            ),
            S(
                "cards",
                cards(
                    (
                        "fa-file-signature",
                        "Agreed Scope",
                        "Deliverables, responsibilities and price are written down first.",
                    ),
                    (
                        "fa-user-check",
                        "A Responsible Contact",
                        "A Project Manager coordinates the work and your questions.",
                    ),
                    ("fa-clipboard-check", "Quality Reviews", "Work is checked against the agreed criteria."),
                    (
                        "fa-box-archive",
                        "Documented Handover",
                        "You receive the files, access notes and instructions agreed.",
                    ),
                ),
                title="Why Wise Teck",
                lined=True,
                columns=4,
                divider_after="b",
            ),
            faq(
                (
                    "What does Wise Teck do?",
                    "Wise Teck provides four digital services: [AI automation](/services/ai-automation/), [e-commerce and "
                    "digital marketing](/services/e-commerce/), [video editing](/services/video-editing/) and [web and "
                    "mobile development](/services/web-mobile/).",
                ),
                (
                    "How do I get a price?",
                    "Send a short brief through the [quote form](/contact/#quote). We review the requirement and agree the "
                    "scope before quoting. The quotation confirms price and availability.",
                ),
                (
                    "Can you support us every month?",
                    "Yes. [Managed monthly services](/engagement-models/#monthly) reserve agreed capacity for priority "
                    "tasks, with progress reporting.",
                ),
                (
                    "Where are you based?",
                    "Wise Teck is based in Lahore, Pakistan, and also works with clients remotely.",
                ),
                title="Questions Clients Ask",
            ),
            band("Ready to Start?", "Send a short brief and tell us the result you need."),
        ],
    ),
    "services": (
        "Digital Services in Pakistan | Wise Teck",
        "Explore AI automation, e-commerce and marketing, video editing, web and mobile development.",
        [
            hero(
                "Services",
                "Digital services and engagement choices",
                "engagement choices",
                "Tell us what your business needs. Start with a specific result or recurring work. We will assess scope "
                "and availability before preparing a quotation.",
                "dc9316afc7511a2d",
                "Designers and developers working at a shared desk",
                button2_label="Engagement Models",
                button2_url="/engagement-models/",
                button2_icon="fa-handshake",
            ),
            S(
                "offers",
                item_group="service",
                title="Our Four Service Areas",
                lined=True,
                columns=2,
                item_label="View service",
                divider_after="a",
            ),
            S(
                "offers",
                item_group="engagement",
                title="Ways to Work With Us",
                lined=True,
                columns=3,
                item_label="See how it works",
            ),
            band("Not Sure Which Service Fits?", "Describe the problem and choose “Help me choose” in the form."),
        ],
    ),
    "services/e-commerce": (
        "E-Commerce & Digital Marketing Services | Wise Teck",
        "Product listings, Shopify store support where available, catalogue updates, content and campaign reporting.",
        service_page(
            "e-commerce",
            "E-Commerce & Digital Marketing",
            "E-Commerce & Digital Marketing",
            "Digital Marketing",
            "Keep your online store accurate, easier to browse and up to date. We scope store operations, listing "
            "improvements and recurring content support for online sellers.",
            "7aaf4e3b12967b95",
            "Two people reviewing product listings on a desktop screen",
            [
                (
                    "fa-tags",
                    "Product Listings",
                    "Titles, descriptions, images, variants and quality checks across your catalogue.",
                ),
                (
                    "fa-store",
                    "Store Setup and Updates",
                    "Collections, product pages, navigation and approved platform configuration.",
                ),
                (
                    "fa-boxes-stacked",
                    "Research and Stock Data",
                    "Product research, stock-data support, store reports and prepared catalogue batches.",
                ),
                (
                    "fa-bullhorn",
                    "Digital Marketing Support",
                    "Creative briefs, product content, basic on-page content and campaign reporting.",
                ),
            ],
            "An online retailer needs a cleaned product catalogue with consistent variants and imagery.",
            [
                ("fa-clipboard-list", "Brief", "Store & sample"),
                ("fa-ruler-combined", "Scope", "Access & standards"),
                ("fa-pen-to-square", "Work", "Listings & updates"),
                ("fa-circle-check", "Review", "Check & report"),
            ],
            "You receive updated listings or store changes, reviewed files and a summary. Quantities, revisions and "
            "platform costs are agreed first.\n\nChoose a catalogue audit, a listing project or monthly store support. "
            "Ad spend and subscriptions are quoted separately.",
            [
                ("Do you support Shopify?", "We assess the platform and the access required before quoting."),
                ("Can you guarantee sales?", "No. Demand, spend, pricing and fulfilment affect sales."),
            ],
        ),
    ),
    "services/ai-automation": (
        "AI Automation Services in Pakistan | Wise Teck",
        "Workflow automation, AI chatbots, AI agents, CRM data integration and ongoing automation support.",
        service_page(
            "ai-automation",
            "AI Automation",
            "AI Automation",
            "Automation",
            "Reduce repetitive data entry and improve handoffs. We scope automation around the actual business process "
            "and the decisions your people must control.",
            "6c0ba16c74363533",
            "Analyst checking automated reports on two monitors",
            [
                (
                    "fa-gears",
                    "Workflow Automation",
                    "API integration for form intake, lead routing, notifications, reporting and CRM handoffs.",
                ),
                (
                    "fa-comments",
                    "Chatbots and Assistants",
                    "AI chatbots, task-specific agents and knowledge-base assistants that answer from approved information and escalate clearly.",
                ),
                (
                    "fa-file-lines",
                    "Messaging and Documents",
                    "WhatsApp or voice agent integrations, document extraction and e-commerce workflows. Scope and permissions apply.",
                ),
                (
                    "fa-chart-line",
                    "Monitoring and Maintenance",
                    "Testing, maintenance and workflow improvements after launch.",
                ),
            ],
            "An agency wants enquiries routed from a form to its CRM, with a human reviewing exceptions.",
            [
                ("fa-map", "Map", "Input & outcome"),
                ("fa-flask", "Prototype", "Safe test data"),
                ("fa-plug", "Integrate", "Permissions & checks"),
                ("fa-circle-check", "Review", "Monitor & handover"),
            ],
            "You receive an agreed workflow or prototype, test results, exception rules and a handover.\n\nAPI, hosting "
            "and model charges are quoted separately. Choose a one-time build or a monthly workflow backlog.",
            [
                (
                    "How much does automation cost?",
                    "A quote depends on the systems, complexity, usage and testing involved.",
                ),
                ("Can it connect to my CRM?", "We assess access, data and supported integrations first."),
            ],
            note="Planning your first automation? Read [how to automate routine work responsibly]"
            "(/blog/ai-automation-reshaping-everyday-it-work/).",
        ),
    ),
    "services/video-editing": (
        "Video Editing Services | Wise Teck",
        "Short-form videos, reels, YouTube editing, product videos, captions and recurring editing support.",
        service_page(
            "video-editing",
            "Video Editing",
            "Video Editing",
            "Editing",
            "Turn authorised footage into purposeful videos. We help brands, agencies, creators and retailers prepare "
            "content for the intended audience and platform.",
            "5ab3b48cdaa4dbba",
            "Video editor working on a timeline across several screens",
            [
                ("fa-mobile-screen", "Short-Form Video", "Reels, promotional and product clips, and social content."),
                (
                    "fa-clapperboard",
                    "Long-Form Edits",
                    "YouTube, interview, training or other long edits within the agreed format.",
                ),
                (
                    "fa-closed-captioning",
                    "Captions and Finish",
                    "Captions, audio cleanup, pacing, transitions and approved brand elements.",
                ),
                (
                    "fa-crop-simple",
                    "Platform Versions",
                    "Agreed aspect ratios and export formats, using licensed or approved assets.",
                ),
            ],
            "A brand has existing footage and needs consistent short-form product videos.",
            [
                ("fa-clipboard-list", "Brief", "Audience & footage"),
                ("fa-scissors", "First Cut", "Story & pacing"),
                ("fa-comment-dots", "Feedback", "Agreed revisions"),
                ("fa-file-export", "Export", "Final formats"),
            ],
            "You receive the edited files with agreed captions and exports. Source files, footage, stock assets, music, "
            "revisions and the delivery schedule are defined in advance.\n\nCommission an individual edit or a monthly "
            "content queue.",
            [
                ("Can you edit Reels and Shorts?", "We can scope the style, footage, length and approved turnaround."),
                ("How many revisions are included?", "Included revisions and change requests are agreed in the quote."),
            ],
        ),
    ),
    "services/web-mobile": (
        "Web & Mobile App Development Services | Wise Teck",
        "Responsive websites, mobile applications and scoped features, integrations, maintenance and development support.",
        service_page(
            "web-mobile",
            "Web & Mobile Development",
            "Web & Mobile Application Development",
            "Application Development",
            "Build or improve customer-facing digital experiences. We scope website projects, application features, "
            "prototypes and ongoing improvements based on the requirement.",
            "df2bda0d66ae9b44",
            "Developer writing code on three monitors",
            [
                (
                    "fa-globe",
                    "Websites",
                    "Responsive business websites, landing pages, booking forms and enquiry journeys.",
                ),
                (
                    "fa-mobile-screen-button",
                    "Mobile Apps",
                    "Application UI, mobile prototypes or tested features within the agreed scope.",
                ),
                (
                    "fa-code",
                    "Backend and Integration",
                    "Backend features, API integration, data handling, bug fixes and performance improvements.",
                ),
                (
                    "fa-screwdriver-wrench",
                    "Maintenance",
                    "Website and app maintenance and prioritised feature development.",
                ),
            ],
            "A service firm needs a responsive booking and enquiry flow connected to its current system.",
            [
                ("fa-magnifying-glass", "Discover", "Users & scope"),
                ("fa-pen-ruler", "Design", "Screens & flows"),
                ("fa-laptop-code", "Build", "Implement & test"),
                ("fa-box-archive", "Handover", "Review & guide"),
            ],
            "You receive agreed code, screens or a tested deployment, with review evidence and handover instructions.\n\n"
            "Hosting, licence fees, code ownership, store submission and support are defined in the contract. Choose a "
            "project or monthly maintenance.",
            [
                ("Can you build a complete app?", "We assess features, security and capacity before committing."),
                ("Do you provide maintenance?", "Yes. Recurring maintenance or a development backlog can be scoped."),
            ],
            note="Working with a new supplier? Use our [access and handover checklist]"
            "(/blog/cybersecurity-basics-every-it-professional-should-master/).",
        ),
    ),
    "engagement-models": (
        "Project Services & Monthly Digital Support | Wise Teck",
        "Compare one-time project delivery and managed monthly services, and see how we agree scope, price and handover.",
        [
            hero(
                "Engagement Models",
                "Choose the arrangement that fits your work",
                "fits your work",
                "We agree deliverables, responsibilities and price before work starts.",
                "392e716c3ec21fa1",
                "Team member at a laptop in a shared office",
                button_url=quote(engagement="project"),
                button2_label="Monthly Support",
                button2_url="#monthly",
                button2_icon="fa-rotate",
            ),
            S(
                "table",
                [
                    I(
                        "Project-based services",
                        bullets="Wise Teck coordinates the agreed deliverable.\nProject quote.\nA specific output and deadline.",
                        link_url="/engagement-models/#project",
                    ),
                    I(
                        "Managed monthly services",
                        bullets="Wise Teck manages the agreed capacity and backlog.\nMonthly quote.\n"
                        "Recurring tasks and reporting.",
                        link_url=MONTHLY,
                    ),
                    I(
                        "Staff augmentation",
                        bullets="Agreed client priorities; Wise Teck coordinates the resource and oversight as contracted.\n"
                        "Monthly resource quote.\nExtending an existing team.",
                        link_url="/staff-augmentation/",
                    ),
                ],
                anchor="project",
                title="Compare Engagement Models",
                lined=True,
                list_items="Model\nWho coordinates the work\nBilling\nSuited for",
                note="The quote confirms price and availability.",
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
                title="How We Work With Clients",
                lined=True,
                item_label="Step",
                divider_after="b",
            ),
            S(
                "split",
                anchor="monthly",
                eyebrow="Managed Monthly Services",
                title="Monthly Support for Recurring Work",
                highlight="Recurring Work",
                body="Reserve agreed capacity each month for priority tasks and progress reporting. We agree which tasks "
                "are included, working hours, delivery priorities and the monthly price before work begins.\n\n"
                "Third-party subscriptions, stock assets, hosting and API fees, and major new work are quoted separately.",
                button_label="Request a Monthly Quote",
                button_url=quote(engagement="monthly"),
                visual="checklist",
                list_title="Confirmed in your quote",
                list_items="Working hours and time zone\nTurnaround and priorities\nBilling date and validity\n"
                "Unused hours and overage approval\nRenewal and cancellation",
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
                        "content support\nLarger prioritised store backlog",
                    ),
                    I(
                        "AI Automation",
                        bullets="Workflow checks, small fixes\nWorkflow development, integration and maintenance\n"
                        "Multi-workflow backlog, monitoring, test results",
                    ),
                    I(
                        "Video Editing",
                        bullets="Short clips, basic edits and captions\nRecurring content edits and export formats\n"
                        "Larger agreed queue and review",
                    ),
                    I(
                        "Web & Mobile Development",
                        bullets="Small updates, fixes and checks\nFeatures, integrations and maintenance\n"
                        "Prioritised enhancements and regression tests",
                    ),
                ],
                is_active=False,  # hours and prices wait for management approval (specification p. 12)
                title="Monthly Packages",
                lined=True,
                list_items="Service area\nStarter / 20 h\nGrowth / 40 h\nScale / 80 h",
            ),
            S(
                "split",
                show_when="staff-augmentation",
                eyebrow="Staff Augmentation",
                title="Need Dedicated Staff Instead?",
                body="Discuss a part-time or full-time resource with an agreed role and schedule. Managed monthly capacity "
                "is not a full-time staffing contract.",
                button_label="Staff Augmentation",
                button_url="/staff-augmentation/",
                button_style="purple",
            ),
            band("Ready to Agree a Scope?", "Tell us the work, the timing and the result you expect."),
        ],
    ),
    "staff-augmentation": (
        "IT Staff Augmentation & Technical Resources | Wise Teck",
        "Discuss part-time or full-time AI automation, e-commerce, video editing and web/mobile resources for your team.",
        [
            hero(
                "Staff Augmentation",
                "Extend your team for a defined role and schedule",
                "defined role and schedule",
                "Tell us the technical skills, tasks, time zone and level of support you need. We assess suitable qualified "
                "resources and agree responsibilities before onboarding.",
                "69c58a1710ee0e81",
                "Designer working on a large monitor",
                parent=["Engagement Models | /engagement-models/"],
                button_label="Discuss a Resource",
                button_url=quote(engagement="staff-augmentation"),
            ),
            S(
                "table",
                [
                    I("AI Automation", bullets="Workflow development, integration, testing and maintenance."),
                    I(
                        "E-Commerce & Digital Marketing",
                        bullets="Catalogue and store operations, product content and agreed marketing tasks.",
                    ),
                    I("Video Editing", bullets="Recurring edits, captions, review and agreed exports."),
                    I("Web & Mobile Development", bullets="Scoped features, fixes, integrations and maintenance."),
                ],
                title="Resource Roles",
                lined=True,
                list_items="Service area\nExamples of agreed responsibilities",
                note="Choose a part-time or full-time monthly schedule where available. Tasks, reporting, oversight, hours, "
                "equipment, access and handover are documented in the quotation or contract.",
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
                ("How much does a resource cost?", "A monthly quote depends on role, skills, hours and availability."),
                ("Who directs the work?", "Task priorities and Wise Teck coordination are agreed in the contract."),
                (
                    "Can I change the arrangement?",
                    "Replacement, notice, termination and handover terms are agreed before engagement.",
                ),
                title="Questions Clients Ask",
            ),
            band(
                "Discuss a Technical Resource",
                "Tell us the role, the hours and the tools your team uses.",
                url=quote(engagement="staff-augmentation"),
            ),
        ],
    ),
    "portfolio": (
        "Portfolio & Project Examples | Wise Teck",
        "View authorized client work, reviewed demonstrations and commercially relevant project examples.",
        [
            hero(
                "Portfolio",
                "Digital work by service and project type",
                "service and project type",
                "See the problem, approach, output and review evidence. Demonstrations and training projects are labelled "
                "separately from client work.",
                "e7185e965ca0e899",
                "Designer reviewing artwork on a monitor",
            ),
            S(
                "projects",
                title="Reviewed Projects",
                lined=True,
                item_label="View project",
                list_title="All services",
                list_items="Problem\nAgreed scope\nApproach\nTools\nOur contribution\nReviewed output\nResults\nLimitations",
            ),
            band("Discuss a Similar Project", "Tell us what you would like to achieve."),
        ],
    ),
    "about": (
        "About Wise Teck | Digital Services & Project Delivery",
        "Learn about Wise Teck's service areas, engagement options and delivery approach.",
        [
            hero(
                "About",
                "About Wise Teck",
                "Wise Teck",
                "A Lahore-based technology services unit for businesses, online retailers, agencies, entrepreneurs and "
                "institutions.",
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
                title="One Team for Projects and Recurring Support",
                highlight="Recurring Support",
                body="We coordinate defined digital projects and recurring support across four service areas. Clients "
                "receive clear requirements, a responsible point of contact and work reviewed against agreed criteria.",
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
                eyebrow="How We Are Organised",
                title="Coordinated by a Project Manager",
                highlight="Project Manager",
                body="A Project Manager coordinates work with designated reviewers. Where a project includes supervised "
                "contributors, their involvement is agreed with the client.\n\n"
                "Wise Teck operates under the Self-Earning Department of WISE Self-Earning Village, an initiative of WISE "
                "Education Society.",
                visual="photo",
                image=photo("dc9316afc7511a2d"),
                image_alt="Designers and developers working at a shared desk",
                image_side="left",
                divider_after="b",
            ),
            S(
                "offers",
                item_group="service",
                title="Our Service Areas",
                lined=True,
                columns=4,
                item_label="View service",
            ),
            band("Discuss Your Project", "Tell us what your business needs and when."),
        ],
    ),
    "contact": (
        "Contact Wise Teck | Request a Project Quote",
        "Send a digital project, managed monthly service or partnership requirement for review.",
        [
            hero(
                "Contact",
                "Let's discuss your requirements",
                "your requirements",
                "Tell us what you would like to achieve, your expected output and preferred timing. We will review the "
                "requirements and contact you about the next step.",
                "a4f0c5a61f39b9e9",
                "Person on a video call at a desk",
                button_label="Send a Brief",
                button_url="#quote",
                button_icon="fa-arrow-down",
            ),
            S(
                "quote_form",
                [
                    I("Call or WhatsApp", icon="fa-phone", text="{phone}"),
                    I("Email", icon="fa-envelope", text="{email}"),
                    I("Visit", icon="fa-location-dot", text="{address}"),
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
        "Insights | Wise Teck",
        "Practical business guidance about automation, store operations, video content and digital delivery.",
        [
            hero(
                "Insights",
                "Practical ideas for digital projects",
                "digital projects",
                "Explore practical ideas for preparing a digital project, choosing recurring support and reviewing a "
                "deliverable.",
                "950c530c2f6aa341",
                "Person taking notes beside a laptop",
                button_label="Explore Our Services",
                button_url="/services/",
            ),
            S("blog_list", title="Latest Articles", lined=True, item_label="Read article", sub_title="More Insights"),
            band("Have a Project in Mind?", "Send a short brief and we will review it."),
        ],
    ),
}

# name, code, kind, icon, address, shown, text
OFFERS = [
    ("E-Commerce & Digital Marketing", "e-commerce", "service", "fa-cart-shopping", SHOP, True,
     "Product listings, store content, catalogue operations and campaign support."),
    ("AI Automation", "ai-automation", "service", "fa-robot", AI, True,
     "Workflow integration, chatbots, assisted tasks and automation maintenance."),
    ("Video Editing", "video-editing", "service", "fa-film", VIDEO, True,
     "Short videos, product content, longer edits and captioned content."),
    ("Web & Mobile Development", "web-mobile", "service", "fa-laptop-code", WEB, True,
     "Responsive websites, application features, integrations and maintenance."),
    ("Project-Based Services", "project", "engagement", "fa-diagram-project", "/engagement-models/#project", True,
     "One defined result with an agreed scope, milestones and project quote."),
    ("Managed Monthly Services", "monthly", "engagement", "fa-rotate", MONTHLY, True,
     "Recurring support and a prioritised task queue."),
    ("Staff Augmentation", "staff-augmentation", "engagement", "fa-user-plus", "/staff-augmentation/", False,
     "Extend your team with a qualified resource."),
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
            ("Web & Mobile Development", WEB),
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
    "topbar_text": "",
    "registration": "",
    "apply_label": "Request a Quote",
    "apply_url": QUOTE,
    "footer_text": "Digital services for businesses. Wise Teck operates under the Self-Earning Department of WISE "
    "Self-Earning Village, an initiative of WISE Education Society.",
    "footer_contact_title": "Contact",
    "copyright": "© 2027 Wise Teck. All rights reserved.",
    "meta_description": "AI automation, e-commerce, video editing and web & mobile development for businesses in Lahore, "
    "Pakistan and remotely.",
    "trend_keywords": "AI automation services, video editing services, web development Lahore, Shopify store support",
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
        "content": """<p>Before a supplier begins a website, store or automation task, agree who needs access, what they may change and what information can be shared.</p>
<h2>During the project</h2>
<ul><li>Use unique accounts, never a shared login.</li><li>Give limited permissions: only what the task needs.</li><li>Turn on multi-factor authentication where it is supported.</li><li>Keep passwords, API keys and private records out of project examples and screenshots.</li></ul>
<h2>At handover</h2>
<p>Confirm ownership of files and accounts, remove temporary access, list known issues, document recovery steps and identify a contact for concerns.</p>
<h2>Handover checklist</h2>
<ul><li>Account owner confirmed</li><li>Permitted roles reviewed</li><li>Multi-factor authentication on</li><li>Recovery contact named</li><li>Temporary access removed</li><li>Backup and recovery procedure documented</li></ul>
<p>This is a practical delivery checklist, not a security guarantee. For more on protecting accounts, see <a href="https://www.cisa.gov/secure-our-world" rel="noopener" target="_blank">CISA's account security guidance</a>.</p>
<p>Starting a build? See our <a href="/services/web-mobile/">web and mobile development service</a> or <a href="/contact/?service=web-mobile#quote">discuss your project</a>.</p>""",
    },
}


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
        for n, (name, code, kind, icon, url, shown, text) in enumerate(OFFERS, 1):
            values = {"name": name, "kind": kind, "icon": icon, "link_url": url, "short_description": text}
            Service.objects.update_or_create(
                code=code, defaults={**values, "display_order": n * 10, "is_active": shown}
            )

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
