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
- Deploy: `vercel deploy --prod` from this folder. The demo account can open every admin screen but saves nothing
  (core/permissions.py).
