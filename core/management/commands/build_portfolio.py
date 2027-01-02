# ruff: noqa: E501 - each line is one sentence of site wording
"""Fill the portfolio with Wise Teck's own demonstrations and concept videos (photos: media/seed/portfolio/).

Only adds projects that are not there yet, so wording edited in the admin is never overwritten. Projects that still
need a screenshot are added as drafts: Content → Portfolio → add the photo, name the reviewer, tick the permission, publish.

    py -3.13 manage.py build_portfolio
"""

from django.core.cache import cache
from django.core.management.base import BaseCommand

from core.models import Project, Service

REVIEWER = "Salman Akbar"  # asked for these to be published on 2 January 2027
AI, SHOP, VIDEO, MOBILE = "ai-automation", "e-commerce", "video-editing", "mobile-app"
SITES = "website-development"
SAMPLE = "This is a demonstration with sample data."
CONCEPT = "This is a concept video for a made-up brand, produced to show our editing."
KINDS = {"bonline-store-builder": "product", "car-parts-fitment-tool": "product", "shopify-order-alerts": "client"}
DEMO, WATCH, VISIT = "Try the live demo", "Watch the video", "Visit the live demo"

# slug, title, service, photo, short description, problem, approach, output, tools, limitations, link label, link
PROJECTS = [
    (
        "ai-invoice-processing", "Invoices That Check Themselves", AI, "ai-invoice",
        "Upload a PDF invoice and get a clean, checked record. Handwriting included.",
        "Checking supplier invoices by hand is slow, and small mistakes are easy to miss: a missing tax number, a total "
        "that does not add up, a scan nobody can read.",
        "An AI model reads each PDF and turns it into an editable record with the supplier, taxes, discounts and returns. "
        "Every field carries a confidence score, and the app checks that the totals add up.",
        "Doubtful invoices go to a review queue, where a person compares each field with the original and approves it. "
        "Dashboards show invoice value, tax and top suppliers, with export to Excel.",
        "Python, FastAPI, Gemini, PostgreSQL, React, TypeScript",
        f"{SAMPLE} It resets every 24 hours. Please do not upload confidential invoices.",
        DEMO, "https://ai-invoice-checker-sepia.vercel.app/",
    ),
    (
        "ai-phone-agent", "A Phone Agent That Updates Your CRM", AI, "omnidial",
        "An AI agent that answers, listens, hands over to a person and writes up every call.",
        "Teams spend hours on calls, then spend more time typing what was said into the CRM.",
        "OmniDial talks with the caller in real time. Callers can interrupt it, and it passes the call to a person when "
        "one is needed.",
        "After each call, the summary and next step are saved to the CRM, so your team can start with the follow-up.",
        "Next.js, PostgreSQL, Twilio, Retell, OpenAI, Zoho CRM, GoHighLevel",
        f"{SAMPLE} Real calls need your own telephone and AI accounts. Ask us for a demo login.",
        DEMO, "https://omnidial-demo.vercel.app",
    ),
    (
        "education-website-admin", "A Website You Can Change Anytime, Anywhere", SITES, "education-website",
        "A dynamic website: edit text, photos and pages from any browser, without calling a developer.",
        "A new price, a new photo, a new phone number. On many websites, each small change means a message to the developer "
        "and a wait.",
        "We built a dynamic website with its own admin panel. Sign in from a phone or laptop, change the words or photos, "
        "preview the page and publish. Your visitors see the new version without a developer touching the code.",
        "Staff can add pages, rearrange sections, edit menus, change colours, schedule a page for later and restore an "
        "earlier version after a mistake. The dashboard also shows visitor figures and search checks.",
        "Python, Django, PostgreSQL, Nginx",
        "This is our own project. The demonstration is a separate copy of the site.",
        VISIT, "https://wise-teck-demo.vercel.app",
    ),
    (
        "factory-pos-inventory", "One System for a Whole Shoe Factory", SITES, "factory-pos",
        "Sales, stock by size, credit, cheques and dispatch, together in one place.",
        "A footwear business has to track every article by colour and size, along with buyer credit, cheques and "
        "deliveries. In separate registers, the figures soon disagree.",
        "We brought it together: invoices with credit limits, stock by size, purchase orders, buyer ledgers, a cheque "
        "register, dispatch, expenses and day closing. Each user has a role, and actions are logged.",
        "The desktop version keeps working without internet. The online version shares one database across devices.",
        "Electron, React, TypeScript, Tailwind, SQLite, Turso",
        f"{SAMPLE} The brand in it is made up, and it resets every night. Ask us for a demo login.",
        DEMO, "https://shoes-factory-pos.vercel.app",
    ),
    (
        "car-parts-fitment-tool", "Car Parts That Fit, First Time", SHOP, "car-parts",
        "A Shopify store that shows only the parts that fit your car.",
        "Car owners hesitate to order online when they are not sure a part will fit.",
        "We added a year, make and model selector, a VIN lookup, a saved garage and a fit check on product pages.",
        "Shoppers can check the fit from the home page through to the cart.",
        "Shopify, Liquid, JavaScript", "",
        "Visit the store", "https://carpartglobal.com",
    ),
    (
        "hubspot-revenue-dashboards", "HubSpot Automation with Live Dashboards", AI, "hubspot",
        "Fifteen CRM rules, with pipeline, delivery and cash in one view.",
        "CRM data and delivery data told different stories, and receivables were tracked outside HubSpot.",
        "We wrote 15 automation rules for lead routing, escalation, compliance and collections, with dashboards on top.",
        "One view of pipeline, delivery and cash, with accounts at risk flagged for review.",
        "Node.js, HubSpot API, PostgreSQL, Stripe",
        f"{SAMPLE} The company and figures in it are not real. We fit the rules to your own sales process.",
        VISIT, "https://zia-hubspot-automation-suite.vercel.app/",
    ),
    (
        "bonline-store-builder", "Open an Online Store Without Coding", SHOP, "bonline",
        "BOnline lets a small business pick a template, add products and start taking orders.",
        "Many small sellers want their own store, but hiring a developer for the first version is a big step.",
        "We built BOnline to make it a few simple steps: choose a template, edit it visually, add products and publish on "
        "your own domain. Products, stock and orders are managed in one place.",
        "A live store-building platform for small businesses in Pakistan and beyond, with templates, guides and the option "
        "to ask for a custom website or shopping app.",
        "",
        "BOnline is built by Wise Teck. Plans and prices are on the BOnline website.",
        "Visit BOnline", "https://bonline.here/",
    ),
    (
        "daraz-profit-calculator", "Know Your Real Profit on Daraz", SHOP, "pakmetricx",
        "Product research and true profit for online sellers, after every fee and tax.",
        "Once commission, payment fees, tax and shipping come off, many sellers cannot say what they really earned.",
        "PakMetricx works out profit product by product, reads settlement statements order by order, and helps sellers "
        "research products and competing stores before they buy stock.",
        "A complete subscription product with four plans, user roles and an admin panel for its owner.",
        "Node.js, PostgreSQL, React, Vercel",
        "Fees and taxes change, so results should be checked against current Daraz statements.",
        VISIT, "https://pakmetricx.vercel.app",
    ),
    (
        "beauty-clinic-website", "A Clinic Website That Books on WhatsApp", SITES, "clinic-website",
        "An elegant studio website with a booking button on every screen.",
        "A beauty studio needs a website that looks as good as its treatments, makes booking easy and can be updated "
        "without calling a developer.",
        "We designed a calm, mobile-first site for treatments, opening hours and directions, with WhatsApp booking always "
        "in reach.",
        "Staff can change text, photos and treatments right on the page. Try the editor in practice mode: nothing is "
        "saved.",
        "HTML, CSS, JavaScript, Cloudflare Pages",
        "This is a demonstration. Photos are samples and prices are not final.",
        "Try the page editor", "https://foreveryoung-bahria.pages.dev/?try",
    ),
    (
        "editing-showreel", "Editing Showreel", VIDEO, "video-showreel",
        "Ads, shorts and promos in 34 seconds. The quickest way to see our style.",
        "Editing is easier to judge by watching than by reading about it.",
        "We cut our concept work into one short reel, including a split screen that shows the same edit in horizontal, "
        "square and vertical formats.",
        "A 16:9 showreel with music and an end card.",
        "FFmpeg, HTML motion graphics",
        "The reel shows concept videos for made-up brands.",
        WATCH, "https://youtu.be/MWARa_gxVIk",
    ),
    (
        "threat-intelligence-dashboard", "Security News, Sorted by What Matters", AI, "cyber-pulse",
        "A dashboard that ranks security alerts and drafts the first report.",
        "Security teams face more alerts than they can read, and the important ones are easy to miss.",
        "Cyber Pulse collects security news, flags unusual activity and uses AI to sort and summarise alerts.",
        "Analysts start from a ranked list and can request an AI report, with threats matched to the MITRE ATT&CK "
        "framework.",
        "Machine learning, LLM summaries, Vercel",
        "This is a demonstration. AI summaries need review by a security professional.",
        DEMO, "https://cyber-pulse-ochre.vercel.app/",
    ),
    (
        "perfume-3d-reel", "Luxury Perfume in 3D", VIDEO, "video-perfume",
        "A product reel with a 3D bottle: no studio, no camera, any angle.",
        "Filming a luxury product well takes a studio, lighting and a crew.",
        "We modelled the bottle in 3D and directed eight shots, from a close-up of the spray to an overhead view, with "
        "each spray sound timed to the press.",
        "A 21-second vertical reel for Reels, TikTok and Shorts.",
        "Three.js, FFmpeg, HTML motion graphics", CONCEPT, WATCH, "https://youtube.com/shorts/NGts_ZxrYGs",
    ),
    (
        "event-bartender-ad", "An Ad That Opens with a Golden Door", VIDEO, "video-bartender",
        "A cinematic brand ad that moves from a 3D door into a real bar.",
        "A service ad has a few seconds to earn attention before the viewer scrolls on.",
        "A 3D golden door opens towards the camera and leads into live footage. A voiceover and word-by-word captions "
        "carry the message from there.",
        "A 34-second 16:9 ad that ends on a booking card.",
        "Three.js, FFmpeg, AI voice, HTML motion graphics", CONCEPT, WATCH, "https://youtu.be/uYg3CfmJGo4",
    ),
    (
        "coffee-brand-short", "A Coffee Launch in 21 Seconds", VIDEO, "video-coffee",
        "A vertical short that takes a new coffee from roast to first cup.",
        "A new product needs a clear story that fits in a phone screen and a short attention span.",
        "We opened with a hook, then cut three quick beats (roasted, served, crafted) to the music, with a warm colour "
        "grade and animated titles.",
        "A 9:16 short with an offer and an end card.",
        "FFmpeg, HTML motion graphics", CONCEPT, WATCH, "https://youtube.com/shorts/W8SEn-ILJ_Y",
    ),
    (
        "youtube-story-recap", "A YouTube Story People Can Follow", VIDEO, "video-recap",
        "Narration, chapters and captions that keep a story moving.",
        "Long-form viewers leave when the picture stops changing or the story loses its thread.",
        "Every line of narration has its own shot. Chapter titles, callout cards and a progress bar help viewers keep "
        "their place.",
        "A 39-second 16:9 edit with subtitles and a matching thumbnail.",
        "FFmpeg, AI voice, HTML motion graphics",
        "This is a concept video. The café and its figures are fictional.", WATCH, "https://youtu.be/AWWnc1hJotM",
    ),
    (
        "gohighlevel-automation-library", "26 Ready-Made Lead Follow-Ups", AI, "gohighlevel",
        "A library of GoHighLevel automations, from first enquiry to paid invoice.",
        "Many businesses pay for a CRM but still follow up with every lead by hand.",
        "We documented 26 automations for lead capture, instant replies, booking reminders, nurture messages and late "
        "payments, with the steps to set them up.",
        "A browsable library, so you can choose a workflow before you commission one.",
        "GoHighLevel, n8n, Zapier, Webhooks",
        "These are example workflows. Results depend on your business and data.",
        "Browse the library", "https://ghl-usecases.vercel.app",
    ),
    (
        "ai-calling-dashboard-prototype", "See the App Before You Build It", AI, "ai-sales",
        "A clickable prototype for an AI sales-calling platform.",
        "Changing a screen after the software is built costs far more than changing it before.",
        "We built the dashboard first: call activity, transcripts, contacts, a CRM connection screen, retry rules and "
        "four access levels.",
        "A prototype you can click through, so everyone can agree on the screens before full development.",
        "React, TypeScript, Vite, Vercel",
        "This is a prototype with sample data. It does not place calls.",
        "Open the prototype", "https://ai-sales-platform-web-b53j.vercel.app/login",
    ),
    (
        "ai-services-promo", "Ten Seconds to Say What We Do", VIDEO, "video-ai-promo",
        "A fast vertical promo for AI services, with a hook in the first half-second.",
        "A promo for a technical service has to be clear before the viewer swipes.",
        "We used four shots, quick speed changes, moving captions and sound design to carry one clear message.",
        "A 10-second 9:16 promo with an end card.",
        "FFmpeg, CapCut Pro, Premiere Pro",
        "This is our own promotional video.", WATCH, "https://youtube.com/shorts/7WPA-PcBwws",
    ),
    (
        "ai-agent-promo", "Building AI That Works", VIDEO, "video-ai-agent",
        "A neon-lit vertical promo for AI agents, chatbots and voice AI.",
        "AI services are hard to film, because there is no product to hold up to the camera.",
        "We used a futuristic character, light trails and bold captions to give an invisible service a face.",
        "A vertical promo for YouTube Shorts, Reels and TikTok.",
        "", "This is our own promotional video.", WATCH, "https://youtube.com/shorts/ML-L4746bLQ",
    ),
    (
        "ai-developer-promo", "Introducing a Developer in One Short", VIDEO, "video-ai-developer",
        "A colourful personal-brand promo for Salman Akbar, AI developer at Wise Teck.",
        "A specialist has only a few seconds to say who they are and what they do.",
        "We put the name, the role and the logo at the centre and let colour and motion hold attention.",
        "A vertical introduction video that can be reused across social profiles.",
        "", "This is our own promotional video.", WATCH, "https://youtube.com/shorts/GAINs7YKSWI",
    ),
    (
        "shopify-order-alerts", "Every Order Logged, Every Team Member Told", AI, "cover-order-alerts",
        "New Shopify orders go straight into Google Sheets, with a WhatsApp alert to the team.",
        "A Shopify store owner wanted every order in one spreadsheet, and the team told the moment an order came in.",
        "We built a Make.com scenario that watches the store for new orders. It writes each one to Google Sheets with the "
        "order number, customer, city, items, total and payment status.",
        "The team gets a WhatsApp message with the order summary, and nobody has to copy orders by hand.",
        "Make.com, Shopify, Google Sheets, WhatsApp Business API",
        "This is private client work, so there is no public demo. The picture is a diagram of the workflow.",
        "", "",
    ),
    (
        "mall-voice-assistant", "Ask the Mall in English or Urdu", MOBILE, "cover-mall-assistant",
        "A shopping mall assistant that understands voice messages in English, Urdu and Roman Urdu.",
        "Visitors want quick answers: which floor a shop is on, what is on offer, what is happening today.",
        "Visitors type or record a question. The assistant detects the language, searches the mall's own shop, offer and "
        "event information, and replies in the same language.",
        "The mall updates its information in one place, and visitors can also browse the shops in a grid.",
        "Python, FastAPI, OpenAI, React Native",
        "The picture is an illustration. Ask us to walk you through the app.",
        "", "",
    ),
    (
        "service-booking-app", "Book a Service and Watch It Arrive", MOBILE, "cover-service-booking",
        "A mobile app that connects customers with local cleaners, plumbers and electricians.",
        "Customers want to know who is coming, when they will arrive and how to pay.",
        "Customers pick a service, book a time and pay in the app. Once a worker accepts, the customer follows them on a live "
        "map and can chat with them.",
        "Push notifications cover each step. Payments are designed for cards through Stripe and for EasyPaisa in Pakistan.",
        "React Native, Expo, Node.js, Stripe, EasyPaisa",
        "The picture is an illustration. Ask us to walk you through the app.",
        "", "",
    ),
    (
        "luganda-voice-translator", "Speak Luganda, Hear English", AI, "cover-voice-translator",
        "A voice translator that works both ways between Luganda and English.",
        "Many voice tools do not cover smaller languages well, so people cannot simply talk and be understood.",
        "The translator records speech, turns it into text, translates it and reads the answer aloud. We combined several "
        "speech and language services to cover each step.",
        "It works in both directions, from Luganda to English and from English to Luganda.",
        "Python, Google Cloud, Sunbird AI, OpenAI, SpeechBrain",
        "This is a working prototype run from a computer. The picture is an illustration.",
        "", "",
    ),
    (
        "document-chat-assistant", "Ask Your Documents a Question", AI, "cover-document-chat",
        "Upload your files and ask questions in plain language.",
        "The answer is often somewhere in a long PDF, and finding it takes longer than it should.",
        "Upload PDF, Word or text files. The assistant indexes them and finds the passages that match each question.",
        "It answers in a chat window, remembers the conversation and can work across several documents.",
        "Python, Streamlit, OpenAI",
        "This is a prototype. Ask us to show it with your own sample files. The picture is an illustration.",
        "", "",
    ),
]  # fmt: skip

# Added without a screenshot, as drafts: give each one a photo in Content → Portfolio, then publish
DRAFTS = []

# The order on the portfolio page; the first three also show on the home page. The rest follow in the order above.
FIRST = [
    "bonline-store-builder",
    "ai-invoice-processing",
    "service-booking-app",
    "editing-showreel",
    "education-website-admin",
    "mall-voice-assistant",
    "car-parts-fitment-tool",
    "shopify-order-alerts",
    "ai-phone-agent",
]


class Command(BaseCommand):
    help = "Add Wise Teck's demonstrations and concept videos to the portfolio (existing projects are left alone)."

    def handle(self, *args, **options):
        services = {s.code: s for s in Service.objects.exclude(code="")}
        added = 0
        place = {slug: n for n, slug in enumerate(FIRST, 1)}
        for live, rows in ((True, PROJECTS), (False, DRAFTS)):
            for n, row in enumerate(rows, 1):
                slug, title, code, photo, short, problem, approach, output, tools, limits, label, url = row
                _, new = Project.objects.get_or_create(
                    slug=slug,
                    defaults={
                        "title": title,
                        "service": services.get(code),
                        "kind": KINDS.get(slug, "demo"),
                        "image": f"seed/portfolio/{photo}.jpg" if live else "",
                        "image_alt": f"Diagram of the project: {title}"
                        if photo.startswith("cover-")
                        else f"Screen from the project: {title}",
                        "short_description": short,
                        "problem": problem,
                        "approach": approach,
                        "output": output,
                        "tools": tools,
                        "limitations": limits,
                        "link_label": label,
                        "link_url": url,
                        "display_order": (place.get(slug) or len(FIRST) + n) * 10 if live else 900 + n * 10,
                        "reviewer": REVIEWER if live else "",
                        "permission": live,
                        "is_active": live,
                    },
                )
                added += new
        cache.clear()
        self.stdout.write(
            self.style.SUCCESS(f"Portfolio: {added} added, {len(PROJECTS)} public, {len(DRAFTS)} drafts.")
        )
