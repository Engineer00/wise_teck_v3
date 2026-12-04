# Demo copy on Vercel

A separate demo of the site for prospective clients: https://wise-teck-demo.vercel.app (not indexed by search
engines). The live site, wiseteck.dev, runs on the VPS (DEPLOY.md) and does not use any of this.

- `api/index.py` runs the Django app as one Vercel Python function; `vercel.json` sends every request to it, except
  `/static/` and `/media/`, which the build copies into `public/` and Vercel serves directly.
- Database: Neon Postgres (Vercel project wise-teck-demo, Storage tab). `config/settings.py` reads its `DATABASE_URL`.
- Settings (Vercel, Production): `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`,
  `DJANGO_CSRF_TRUSTED_ORIGINS`. Never commit their values.
- Content and accounts are loaded from a PC with `DATABASE_URL` set to the Neon address (`vercel env pull`):
  `migrate`, `seed_content`, `make_image_variants`, then `create_demo_user`.
- Deploy: `vercel deploy --prod` from this folder.
- Private trials (`DEMO_PRIVATE_TRIALS=1`, set on this Vercel project only): everyone who signs in with the demo
  account gets a private copy of the content (core/trial.py), its own PostgreSQL schema. They can change anything,
  add pages and sections, publish, and see it on the demo site, while nobody else sees their changes. Copies are
  dropped after `DEMO_TRIAL_HOURS` (default 6). Contact messages stay hidden, photo uploads are switched off, and
  statistics stay shared. The setting makes Django use `DATABASE_URL_UNPOOLED` (the pooled address does not keep
  the search_path). Without the setting the demo account can open every admin screen but saves nothing
  (core/permissions.py). Never set it on the live server.
