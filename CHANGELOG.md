# Changelog

The record of work on the Wise-Teck website: what changed, why, and where things stand. Newest first.
How to run, test and deploy the site: [README.md](README.md) and [DEPLOY.md](DEPLOY.md).

## 2 January 2027: launch check fixes

- Top banners: a button worded for its page instead of a second "Request a Quote" (migration 0030).
- About: a section on the Chief Executive, Prof. Hamda Tariq (0031), and two developers back in the team (0032); five or more people stand in rows of three.
- Team: Wasif Maqsood is Head of AI, Muhammad Asif is Head of Video Production (migration 0029).
- Menu: the gold line also marks the current page inside a group (the group and its link); a group that is only open has no line.
- Phones and tablets: the circled arrow sits after "Explore Services"; buttons no longer keep their hover look after a tap.
- Tablets: taller photo at the top of inner pages (16:9) and less empty space above it.
- Plainer wording in ten places (migration 0027, changes only text that was not edited in the admin).
- Project titles in Google name the service when it fits.
- WhatsApp links in the top bar, the footer and on a card of their own on the Contact page (migration 0028); footer phone and email open when tapped; contact icons share one size.

## 2 January 2027: customer wording, portfolio and phone view (live since 2 January 2027)

- Every page rewritten for customers in Pakistan and abroad; each service page has its own deliverables and questions.
- Staff augmentation and the 20 / 40 / 80 hour packages are shown, without prices.
- Mobile Application Development (`/services/mobile-app/`) and Website Development (`/services/website-development/`) are now two separate services (owner, 2 January 2027; specification V9 lists only the first).
- Edit buttons: signed-in staff see one on every section, project and article; saving returns to the page.
- Portfolio tabs, including Mobile Application Development and Website Development; a "See All Projects" button on the home and service pages.
- Portfolio: 25 projects with service filters (`build_portfolio`), live products first; five use a drawn cover until there is a screenshot.
- New quote form design; the dropdown no longer cuts its text.
- Hero: side labels clear the 3D platform; the circled arrow points diagonally and moves in a smooth loop.
- Phones: full-height photos, shorter cards, steps and filters, and a WhatsApp / Quote bar.
- Search: new titles and descriptions, service area data, and an `llms.txt` with only the commercial pages.
- Contact details: +92 321 1912662 (calls and WhatsApp) and wiseteck48@gmail.com.
- About: "Meet the Team" with four members; a dark panel stands in until a photo is uploaded.
- Service pages answer "Can we start with something small?" and staff augmentation answers "Who directs their work?" (specification V9 and the sales playbook).
- Checks and open points: `AUDIT-SHEET.md`.

## Current status (23 November 2026)

| | |
| --- | --- |
| **GitHub** | `main` holds the latest version; CI (lint, migrations, production checklist, 108 tests on Python 3.12 + PostgreSQL) passes |
| **Live site** | https://wiseteck.dev runs `main` as of 23 Nov 2026 (`af57acb`, deployed 09:07 UTC): migrations up to 0019, daily Lighthouse panel (waiting for its `LIGHTHOUSE_TOKEN`), SEO fixes and `llms.txt`, menu, hover and top-bar fixes |
| **Next update** | SERVER-ACCESS.md, section 4.6 (git pull or zip). Server security done on 23 Nov (fail2ban, firewall, daily backups) and the server rebooted onto the new kernel; keys-only SSH optional |
| **Server folder** | `/srv/wiseteck/app` (code), `/srv/wiseteck/.env` (settings), `/srv/wiseteck/app/media` (uploads). dehleze.store lives separately in `/home/dehleze/` and is never touched |
| **Passwords** | The server `root` and live admin passwords were changed to strong random ones on 21 Nov 2026 and shared privately. They are never written in this repository (it is public) |

## 2027-01-01: commercial website (branch `feature/commercial-v8`, not live yet)

The site now follows the "WISE Teck Website Content and Architecture V8" specification: a digital-services company for
businesses, not an education programme.

- **Pages (13 public)**: Home, Services, four service pages, Engagement Models, About, Insights with two articles,
  Contact / Request a Quote, Privacy. Staff Augmentation and Portfolio are built but hidden: the first until management
  approves the offer, the second until a reviewed project is published.
- **One switch per offer** (admin: Services > Show): hides its page, menu and footer links, cards, buttons, in-text
  links, quote option, sitemap and `llms.txt` entries together (`core/offers.py`).
- **Request a Quote** form and **Enquiries** in the admin: reference number, status, owner, next action, notes, CSV.
  The enquiry is saved before any email is sent; `manage.py retry_alerts` resends alerts that failed.
- **Portfolio**: a project can only be published with a named reviewer and confirmed permission.
- **SEO**: organisation type, Service and FAQ structured data, sitemap and `llms.txt` follow what is public.
- **Phones and tablets**: comparison tables become cards, labels above full-width inputs, text before its checklist,
  the odd last step centred. Checked at 360, 390, 768, 1024 and 1440px.
- The old email `info@wise-teck.org` is removed: that domain does not exist. Buttons and cards that need an email stay
  hidden until Site Settings has one.
- `manage.py build_commercial --yes` writes the wording. It replaces admin edits on those pages (old versions stay in
  the page history). Migration `0023_commercial_site`.

## 2026-11-29: SEO and final test checklists

- Checked on the live site (read only): wiseteck.dev, http → https, robots.txt, sitemap.xml (16 addresses, all 200,
  all https://wiseteck.dev), the 14 pages, blog posts, navigation and footer links, every link and photo on every
  page at phone width, valid structured data (JSON-LD) for rich results, the mobile menu, the contact form layout on
  a phone, the admin sign-in page and dehleze.store: all pass. Lighthouse (phone): accessibility, best practices and
  SEO 100, performance 58; its biggest saving, text compression, is the gzip step of the pending deploy.
- **www.wiseteck.dev now redirects** (301) to wiseteck.dev, path and query kept: it served a second copy of every page.
  Done in Django (`WwwRedirectMiddleware`) so the shared Nginx file stays untouched; the host is checked against
  ALLOWED_HOSTS first, so it cannot redirect anywhere else.
- **Bing Webmaster Tools code** in Site Settings (migration `0022`), printed as `msvalidate.01`; both verification
  fields keep only the code when the whole meta tag is pasted, and refuse anything else. Bing link on the dashboard's
  tools panel, and an optional tip in the health check.
- Contact form: submitted on a phone (local copy), the page lands on the form with the thank-you notice in view and the
  message in the admin inbox. New test: the alert email goes to every address in Site Settings, and a mail-server
  failure never loses the message or shows the visitor an error.
- Still to do by people (accounts and the server): verify the domain in Search Console and paste its code, submit the
  sitemap, optionally Bing, change the live admin password, download a backup, and deploy (story pages appear in the
  sitemap after migration 0020 runs).

## 2026-11-29: home ecosystem: smaller icons and card

- The three program icons around the logo: 92 → 76px on desktop, 64 → 56px on phones (labels moved in to keep the
  same gap). The card beside it: padding `--pad-card` instead of `--pad-panel` (32 / 24px), heading 22 → 20px,
  check badge 52 → 44px, text and list 16 → 15px with tighter lines: 546 → 478px tall on desktop, 676 → 584px on
  phones. Each rule sits in the cascade layer that owns it (padding: system, text size: type).

## 2026-11-29: content entry checklist, item by item

- Ran the owner's *Content Entry Checklist* over every main page, blog post and success story: data from the
  database, the rest in a real browser at 390 and 1440px (one H1 and no skipped heading levels, every photo loaded,
  every button and internal link opened, anchors present, phone / email links well formed, no sideways scrolling,
  printed title and description equal to the admin's).
- Result: all 14 pages and both blog posts pass every item; the four real stories pass every item. Aima Asif and
  Noshaba had only a one-line quote (no full description): hidden with the owner's approval by migration `0021`
  (only while still as seeded) and in the seed; switch them back on in the admin once their story is written.
- The dashboard's health check now enforces the checklist from here on: blog author, category, published date and
  full content (60+ words); story category and full description; Site Settings phone, email and address present and
  well formed. 97 checks (was 82). New test.

## 2026-11-29: admin panel: users, media library, drag-and-drop order, bulk actions

- **Users** (`/admin/users/`, Admins only): add, edit, block and delete panel accounts with two roles, Editor
  (staff: all content) and Admin (superuser: also users). Django's password rules apply. Guards: nobody can change
  their own role, block or delete themselves, and the last active Admin cannot be removed. A deleted user's changes
  stay in the version history (author shown as "—"). Plus **Change password** for the signed-in user.
- **Media Library** (`/admin/media/`): every uploaded file (not the generated WebP copies) with where it is used and a
  link to that screen; filters In use / Only in history / Not used; upload several photos at once (JPG, PNG, WebP,
  GIF up to 15 MB, checked to be real photos, shrunk like every upload; no SVG, it can carry scripts); **Copy link**
  to reuse a photo in any "…or image link" field; delete only when nothing on the site uses it (its copies go too).
- **Drag-and-drop order**: sections of a page (kept in the page's version history) and the programs, footer, stories,
  team, services and courses lists, by mouse, touch or arrow keys; saves at once and renumbers 10, 20, 30…; only on
  the whole, unfiltered list.
- **Bulk actions** on every list: tick rows (or all), then show / hide, mark read / unread, or delete; each change is
  kept in the version history. Pages are not bulk-deleted (a page takes its sections with it).
- Fixed: the Actions cell in admin tables broke the row (height, border and highlight out of line).
- 11 new tests (120 in all); checked in a browser: dragging saves and survives a reload, keyboard reordering, bulk
  selection, no script errors, no sideways scrolling on a phone.

## 2026-11-28: page audit, four real success stories published

- Checked against the owner's page list: all 14 pages answer at their addresses with their own title and heading;
  blog posts and story pages open; draft preview works (visitors are sent to sign in, staff see a preview bar,
  `noindex`); every internal menu and footer link answers.
- The four real stories from the original site (Rimisha, Kinza, Noor Sayyam, Umm-e-Rubab) were seeded unpublished,
  so their pages answered "not found". Published with the owner's approval: data migration `0020` switches on only
  stories still exactly as seeded (unpublished, no go-live time); the seed now publishes them too. They appear on
  the home slider, the stories list and the sitemap. Aima Asif and Noshaba keep their short quote (no full story
  yet, so no sitemap entry by design).

## 2026-11-28: faster pages (server side), nothing visible changed

- Measured first: on a throttled phone profile the live home page painted after 5-9 s. Two causes: the server
  sends CSS and JavaScript uncompressed (about 290 KB a visit; DEPLOY.md *Step 4* was never applied on the server,
  headers still show the 30-day cache and the nginx version), and Django spent 120-300 ms building each page.
- The footer world-map motif was recomputed on every page view (about 80,000 point-in-polygon tests).
  `motifs.motif()` is now cached per process: the drawings use fixed seeds and colour schemes are applied
  afterwards (`theme.recolor_markup`), so the markup is identical.
- `images.srcset()` opened every photo and checked every WebP copy on disk on each view. The answer is now kept per
  original file (path + modification time + size); replacing a photo changes the key, and a failed copy is retried.
- Result: 16-57 ms per page instead of 120-300 ms (production settings). The HTML of all 15 pages, including a
  colour-scheme preview, is byte-for-byte the same as before; no animation, style or text touched.
- HTTP/2 was left off on purpose: on nginx 1.24 it is switched on per port, so it would also change dehleze.store.

## 2026-11-23: deployed to wiseteck.dev

- The live site moved from `7b9f1ca` (22 Nov) to `af57acb`: everything listed below for 23 Nov. Backup first in
  `/root/deploy-backup-2026-11-23-0810/` (database, uploaded photos, settings file, previous version). The update
  ran as a script on the server (`/root/deploy-2026-11-23.sh`, log next to it) so a dropped connection could not
  interrupt it: pull, install, `check --deploy` (no issues), migrate (0019), collectstatic, restart. 8 seconds.
- Checked on the live site afterwards: every page, `llms.txt`, robots, sitemap and the admin answer; the new CSS and
  JavaScript are served with a new version stamp; the menu button resets on a phone; the top bar lines up at 1024,
  1440, 1585 and 1920px; cards lift on hover; the Lighthouse panel shows its setup steps; dehleze.store untouched.

## 2026-11-23: server secured (fail2ban, firewall, daily backups)

- Read-only check: 298,509 failed root password guesses over SSH in 30 days (25 Oct to 23 Nov), from 2,038
  addresses, mostly username `root`. No break-in: every successful login in 10 days is accounted for. Evidence kept
  on the server in `/root/security-evidence-2026-11-23/`.
- Applied (DEPLOY.md, *Server security*): fail2ban (5 wrong tries in 10 minutes = 1 hour ban, growing to a week for
  repeat offenders; watching `ssh.service`, the Ubuntu 24.04 name), firewall (only 22, 80, 443), daily backups of the
  database and uploaded photos at 02:30 UTC kept 14 days (`/root/backups/`). Both websites checked after each step.
- Rebooted at 09:21 UTC to activate the pending updates (kernel 6.8.0-147 → 6.8.0-149, libc6): the machine was back
  in 7 seconds, both websites in about 15 (nginx 09:21:27, wiseteck 09:21:29); all 8 services active, 0 failed;
  firewall and fail2ban active. Keys-only SSH login remains optional.
- SERVER-ACCESS.md: a step-by-step quick start, what each tool is and why we use it, the important files in the zip.
- The header coin rests face-on (lined up with the top bar) and turns once every 8.5 s.
- Desktop drop-down hover in brand violet, matching the phone menu (it was a cool, bluish lavender). The phone
  menu's violet hover and open states date from 21 Nov and are live; the violet tap colour comes with this update.
- README rewritten to the standard structure: summary and links, badges, contents, features, tech stack, getting
  started, configuration (every environment variable), folder structure, testing, performance, SEO, security
  (with how to report a vulnerability), deployment, design system, contributing, licence. WEBSITE-GUIDE.md: the
  owner's guide as Markdown.

## 2026-11-23: daily Lighthouse on the dashboard, SEO 100, smooth hovers, top bar aligned

- **Daily Google Lighthouse check** (`.github/workflows/lighthouse.yml`): every page in the sitemap, phone and
  desktop, on GitHub's servers at 05:30 Pakistan time. Results on the run page (table, full reports) and, with the
  `LIGHTHOUSE_TOKEN` secret, in a new *Speed & quality* panel on the admin dashboard: average scores with the change
  since the day before, Core Web Vitals of the home page, the most common suggestions, every page's scores.
- **SEO and accessibility fixes Lighthouse found on the live site:** "Read More" links now say which page they open
  (hidden text for Google and screen readers, no visible change); the contact form title is an h2 (no skipped
  heading level); new `/llms.txt` for AI search. Home and blog SEO 92 → 100, contact accessibility 98 → 100.
- **Smooth hovers everywhere:** links fade their colour; cards (programs, services and others) lift again on hover.
  The scroll fade-in had been holding them flat for good.
- **Top bar lines up with the header** at every width: its first item over the logo, its last item over the
  right edge of the Apply button (it was 44px inside above 1280px).
- Measured on the live site (Lighthouse 13.6, 23 Nov): accessibility, best practices and SEO 100 after the fixes;
  speed: home on desktop 89 (main content in 1.1 s), about on desktop 98, blog on a phone 95. Phone speed for every
  page will come from the first daily run (local runs on this PC often lose the speed trace).

## 2026-11-23: menu button resets after closing, brand-violet tap colour

- The phone/tablet menu button now always goes back to its three uneven lines (full, 70%, 45%) after the menu is
  closed. Before, the "lines line up" hover look stayed on after a tap (touch screens keep `:hover` on the last tapped
  element), so from the second time on it showed three equal lines. The hover look is now for a mouse only
  (`@media (hover:hover) and (pointer:fine)`), and after a click the resting icon shows until the mouse leaves.
- Tapping a link or button on a phone flashed the browser's default sky blue. The tap colour is now a light brand
  violet everywhere; the menu button shows a soft lavender ring while pressed.
- Checked in Chrome at 390px by touch (three open/close rounds) and at 1024px with a mouse.

## 2026-11-22: deployed to wiseteck.dev

- The live site moved from the 20 November version (`c119ede`) to `7b9f1ca`: everything from 21 and 22 November.
  Django 6.0.10 → 6.1.3, migrations 0004–0018 applied (content changes only where never edited in the admin).
- Backup taken first on the server: `/root/deploy-backup-2026-11-22-0633/` (database dump, uploaded photos,
  previous commit). It also keeps three files someone had edited directly on the server on 20 Nov and an extra
  migration made there; all of those edits were already in GitHub, so the server copy was reset to GitHub's.
- Checked after the deploy: every page, the sitemap, robots.txt and the admin (including Courses) open; home has its
  six waves; call-to-action band 360px desktop / 560px phone; security headers present; dehleze.store untouched.
- Seen once during the restart: three site workers took longer than 30 seconds while the WebP photo copies were made,
  and were replaced automatically (pages may have failed for a few seconds). Not repeated since.

## 2026-11-22: courses and extra details (the site's version of WordPress ACF custom fields)

- **Content → Courses** (new admin screen): one record per professional paid course with exactly the fields a
  course needs: name, what students learn, icon, duration, fee, weekend schedule, next start date, link, order, show.
  The Professional Paid Courses page lays them out automatically as cards: each card shows only the facts that are
  filled in, a start date disappears by itself once it has passed, and *Enquire Now* opens the contact form with
  "Professional Paid Courses" already chosen (a course can have its own link instead). The courses are also listed
  for Google as structured data (schema.org Course, for courses with a description).
- The hidden "[Placeholder] Course List, Fees & Timings" notice on that page became the new **Courses** section
  (migration 0018, only if the placeholder is unchanged). No courses are seeded: Wise-Teck has not sent its course
  list yet, so the section stays hidden and the live page looks the same until the first course is added.
- **Extra details on sections**: under *Extra details (label + value)* on a section's form, an editor adds rows such
  as *Fee · Rs 15,000* or *Certificate · Included* without a developer. They appear as a small table: in the text
  column of a text + photo / quote / checklist block, and under the cards in icon cards, steps, program strip, photo
  cards, team, services and courses sections. The box is shown only for those section types. Extra details are kept
  in version history and copied into drafts like the cards.
- Checked at 1440, 1024, 768 and 390px with sample courses and details (removed afterwards): gaps between sections
  unchanged (160 / 135 / 119 / 96px), course cards in a row equal height with their links aligned, no sideways
  scrolling; added and saved a detail through the admin in a browser. 11 new tests (94 in total).

## 2026-11-22: equal call-to-action bands, waves between every home section

- **Call-to-action band** (the purple band at the end of each inner page): it had no minimum or maximum height, so
  it varied from page to page with the length of its text (up to 98px apart at 1024px). It now has a **minimum**
  height per screen size, set just above the tallest band: **360px** desktop, **408px** at 1024-1199px, **448px**
  tablet, **560px** phone (`--band-min*` tokens). The content stays centred and the text keeps 40px to the buttons.
  No maximum: a longer text written in the admin makes that band taller instead of being cut off. Checked at 159
  widths from 360 to 1920px: every band is the same height at each width.
- **Home page waves**: the weekend-courses, success-stories and corporate sections had no wave between them, so the
  weekend card read as part of the stories. Waves added after weekend courses and success stories (data migration
  0016 changes them only if they still have no divider; the admin's "Wave divider after" field controls them).
  Gaps between sections are unchanged: 160px desktop, 135px at 1024px, 119px tablet, 96px phone.
- Section heights stay natural everywhere else (equal padding, equal gaps); only the inner heroes and this band
  have a fixed minimum.

## 2026-11-21: responsive polish, owner features, security, performance

### Design system and spacing
- One universal stylesheet (`static/css/wise-teck.css`), every value from a token. Spacing is 100% tokens: every
  margin, padding and gap (378 rules), enforced by `test_spacing_comes_from_tokens`. A second test fails if any
  `var(--token)` is used but never defined.
- Sections keep their natural height and every section has the same padding, so the gap between any two sections is
  the same: **160px desktop, 119px tablet, 96px phone** (forced 560px desktop section heights removed: they made the
  gaps uneven). Wave dividers add no extra space; a heading block never adds space above itself.
- 14 dead spacing rules removed after checking every rule on every page at six widths; verified that no element moved.
- One seamless background on every page (soft violet and champagne glows, faint dot texture); the repeating tile that
  drew hard lines across the page on phones is gone, and inner pages no longer use flat colour bands.
- Inter is the only font, on the site and in the admin, served from the site itself.

### Phones and tablets
- Home hero: 40px between the buttons and the 3D coin diagram at every width; the diagram's lowest label 24px above
  the wave; on phones the diagram's icons scale with it and the side labels sit above their icons, so no label touches
  an icon down to 320px.
- Inner heroes: equal space above the content and below it (to the wave). On phones at least 700px tall with at least
  40px of space each side (11 of 15 pages are exactly 700px; the four content-heavy pages grow just enough). The hero
  photo starts 24px below the wave.
- Inner photo pair: stacked and tilted on phones, 4px apart, the gold/navy frame hugging the photos; stat cards centred
  under the framed photos.
- One card per row; the stories slider shows one story; photo first, text below in photo / quote / checklist sections;
  form fields 16px (no zoom on iPhone); heading levels in order; centred sub-headings.

### Buttons
- Phones and tablets: every button 52px tall and 244px wide (the *Explore Partnerships* size); in a group every button
  is as wide as the widest; hero button pairs centred. Checked: all 35 buttons on every page are 244 x 52px.
- Six long labels shortened so they fit (migration 0015): Visit Earning Centre, Share Your Idea, Incubation Centre,
  Call Us Now, Student Loans.

### Menu (phones and tablets)
- Brand navy-violet blurred backdrop, light brand panel, brand-violet highlight with an accent bar for hover, open
  submenu and the current page; closes on a tap outside or Esc. The Apply Now button keeps the standard pill size.
- Menu button: glossy violet tile with a thin gold rim, stepped lines that turn into an X.

### Sections and cards
- Success stories: large ringed portraits (176px desktop, 112px phones); the two collage photos replaced by clean
  square portraits (migration 0012).
- Collaborators: logo fills the left half of the capsule, name the right half, all three equal size; the "Industry
  Collaborator" line removed (migration 0013).
- Weekend courses: five equal columns on tablet and desktop, two per row on phones.
- About hero: the "A project of Wise Education Society" chip hidden (migration 0014; can be switched back on).

### Photos and images
- The 32 seed photos that were 512px wide replaced by their full-size originals (1408 x 768), same file names.
- Every uploaded photo is served as WebP copies at 480 / 800 / 1200 / 1600px (srcset); `make_image_variants` makes them
  ahead of time. Default 1200 x 630 sharing card.
- The admin shows the best upload size next to every photo field (badge with tooltip); the table is in README.md.

### Owner features (admin)
- Dashboard: cookie-free visitor statistics (views, visitors, trend, top pages, sources, devices), SEO health score
  with fix-it links, Google tools (Search Console with sitemap copy button, Analytics, Trends for the keywords,
  PageSpeed, Rich Results, Business Profile).
- Site Settings: colour scheme (six presets + custom, readability check, preview), announcement bar, 404 page texts,
  contact-form messages, Google Analytics ID, keywords to watch.
- Admin look: calm neutral workspace, midnight-violet sidebar, one violet accent; summary cards, empty states, styled
  file inputs, 3 x 2 colour-scheme picker. The logo keeps its colours in every scheme.

### SEO
- Titles at most 60 characters (brand suffix dropped when it would not fit), descriptions at most 160, canonical and
  prev / next links, sitemap, robots.txt, structured data, 301 redirects on address changes, noindex on drafts and 404.
- Content fixes (migrations 0007, 0010): page titles and blog summaries brought within the limits.
- SEO health in the dashboard: 99/100 on the seed content.

### Performance (simulated mid-range phone, slow 4G)

| Page | Largest content shown: live site | This version |
| --- | --- | --- |
| Home | 12.2 s | 1.8 s |
| About | 8.1 s | 1.7 s |
| Blog | 11.1 s | 1.4 s |
| Blog post | 7.4 s | 1.7 s |

How: self-hosted fonts and icons, WebP photos in the right size, lazy loading, the 3D coin started when the browser is
idle, first-screen content shown at once, home page HTML from 278KB to 86KB.

### Security
- Content-Security-Policy (scripts, styles and fonts from the site only), HSTS, X-Frame-Options, Referrer-Policy,
  Permissions-Policy; `check --deploy` clean.
- Sign-in limited to 5 wrong passwords per address per 15 minutes (only the proxy-added address is trusted); contact
  form limited to 5 messages per 10 minutes; admin sessions end after 8 hours; SVG uploads with scripts refused.
- Read-only server check (21 Nov): about 9,000 password guesses a day against `root` over SSH, no firewall, no
  fail2ban, no backups; no sign of a break-in. Root and admin passwords changed to strong ones the same day. The
  remaining steps (fail2ban, firewall, SSH keys, reboot, daily backups) are in DEPLOY.md, *Server security*.

### Engineering
- Exact dependency pins (Django 6.1.3, the version tested), Ruff lint and format, GitHub Actions CI, Dependabot,
  `.editorconfig`, `.gitattributes`, self-contained 500 page, unused Django admin removed. 82 tests.

## 2026-11-20: universal CSS, test suite, global spacing (the version that is live)
- Universal token stylesheet, cascade layers, fluid sizes; permanent test suite; global spacing system; equal inner
  heroes; phone top bar removed. Commits `c119ede`, `afb262a`, `1fd40fd`.

## 2026-11-19: rebuilt on Django
- The static v3 design rebuilt as a dynamic Django site: every page, section, word, link, photo and setting editable in
  the admin panel (pages, sections, menu, footer, programs, stories, blogs, team, services, redirects, messages),
  drafts, scheduled publishing, version history. Commit `f4a36d1`. Live at https://wiseteck.dev since 20 Nov.

## Before 2026-11-19: static v3 design
- Design iterations of the static site: colour palette (violet, metallic gold, navy), footer, inner banners, feature
  photos, ecosystem orbit, universal layout system and mobile pass.

## Decisions (and why)

| Decision | Why |
| --- | --- |
| Equal spacing, not equal section heights | Forced equal heights leave short sections with extra space, which makes the gaps unequal; equal padding is the industry standard |
| Home hero fills the first screen; inner heroes share one height (phones: at least 700px) | Standard for home and inner pages; phones keep at least 40px around the content |
| Buttons 244 x 52px on phones and tablets, groups equal width | One button size everywhere; long labels shortened instead of making buttons wider |
| Hero text first on phones, photos first in content sections | The headline and buttons must be visible without scrolling; content sections read like cards |
| Inter only, one family | Consistent, premium, light to load |
| The logo keeps its colours in every colour scheme | A brand mark never recolours automatically; upload a new logo to change it |
| The admin has its own calm palette | Like Shopify or Stripe admin: the tool stays the same whatever the website's scheme |
| Fixed: type scale, spacing, layout, wave shapes | So nothing an editor changes can break the phone layout |

## Open items
- **Server security:** do the steps in DEPLOY.md once (fail2ban, firewall, key-only SSH, daily backups). The server
  has no automatic backups yet; the only copy is the one taken before the 22 Nov deploy.
- **Small server fixes (optional):** send www.wiseteck.dev to wiseteck.dev with a redirect (it shows the site
  directly; its canonical link already points to wiseteck.dev); stop the Gunicorn 27 warning "Control server error:
  Permission denied: /var/www/.gunicorn" in the site log (harmless).
- **Courses:** add Wise-Teck's courses in Content → Courses; the course list appears on the Professional Paid Courses
  page with the first one.
- **Owner accounts:** verify Google Search Console and submit the sitemap; create the Google Business Profile;
  optionally add a Google Analytics ID.
- **Server tidy-up:** remove `/root/attack.sh`, `/root/attack-report.txt` (an analysis report) and the empty
  `/var/www/wiseteck` folder.
- **Later:** a CSS consolidation pass (fold the old v3 override rules into single definitions, replace one-off tokens
  with a scale, add Stylelint); Search Console figures inside the admin (needs a Google Cloud service account).
