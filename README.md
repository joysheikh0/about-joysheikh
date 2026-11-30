# Dynamic Personal Portfolio — Python FastAPI

Original four public pages, images, CSS, layout, animations and navigation are retained. The HTML is now rendered by Python; the three content grids fetch published content from the API. No Next.js or Node backend is required.

## 1. Local setup (Windows PowerShell / VS Code)

Open this extracted folder (the folder containing `app.py`). Python 3.11 or 3.12 recommended.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `.env` in VS Code. Set `ADMIN_PASSWORD` to a unique strong password of at least 12 characters, and paste the generated secret in `SESSION_SECRET`. Keep both private. Leave `DATABASE_URL` empty for local SQLite. Do not commit `.env`.

```powershell
.venv\Scripts\python.exe -m uvicorn app:app --reload
```

Public site: http://127.0.0.1:8000/  
Admin: http://127.0.0.1:8000/admin

The local database `site.sqlite3` is created automatically. The original homepage content is used until settings are saved. The three content lists start empty, as in the original ZIP. No invented posts or achievements were added. Existing placeholder experience cards are retained and can be edited or removed.

## 2. Admin workflow

- Website settings: profile name, subtitle, hero, About, footer, profile/about images, focus, experience, updates, existing social/contact links and per-page SEO title/description. Save settings after editing.
- Blog, Travel, Projects: create, edit, save as draft, publish, unpublish and delete items. The original categories are used. Each published item gets a detail page and appears in the sitemap. The full text is plain text; use line breaks for paragraphs.
- Images: choose a file under 2 MB, press Upload image, then save the content/settings. Images are resized/re-encoded to JPEG, with original metadata removed. Image URLs are also supported. Uploaded images are publicly accessible by URL even if the item is a draft; do not upload private media. Deleting an entry does not delete its uploaded image. There is no standalone media library or video upload yet.
- Only one admin account is supported. Login uses the server-side environment password, signed expiring HttpOnly cookie, CSRF checks, and basic rate limiting. Change SESSION_SECRET to revoke all existing sessions. Review security before production; this is not an independently audited system.

## 3. Vercel + persistent PostgreSQL (Supabase)

Do not replace the live site until you have checked a preview. Keep the current Git branch or a backup of the original ZIP. Vercel supports FastAPI projects with a root `app.py` and `requirements.txt`: https://vercel.com/docs/frameworks/backend/fastapi

1. Create a PostgreSQL database using a provider you are eligible to use (e.g. Supabase, with a parent/guardian if required by the service). Obtain a Python-compatible PostgreSQL connection string, preferably the provider's session pooler with SSL (`sslmode=require`). Use `postgresql://...`, not an HTTP API URL. Keep it secret. The database user must be able to create the four CMS tables.
2. In Vercel project settings, add `DATABASE_URL`, `ADMIN_PASSWORD`, `SESSION_SECRET` and `SITE_URL` as environment variables for the appropriate environment. Generate a separate secret and password for production. `SITE_URL` should be your existing public URL, without trailing slash. Production will refuse SQLite fallback. No credentials are included in this project.
3. Use a new Git branch for the migration. Copy the extracted project into the existing repository root (not inside another folder), keeping `.git`. Remove the old root HTML/CSS/JS and old `blog/`, `projects/`, `travel/` directories after verifying the new `templates/` and `public/` copies. Do not remove unrelated repository files blindly. Commit and push the new branch. Do not commit `.env` or the local database.
4. In Vercel select the FastAPI framework preset if it is not auto-detected. Clear incompatible old static build/output overrides. Verify that `templates/` is included in the Python deployment and `public/` is served. Check the preview routes and admin login. Vercel deployment and PostgreSQL integration have not been tested in this environment.
5. After confirming the preview, merge to the production branch. Keep the same Vercel URL. Recheck Search Console verification, sitemap, and URL Inspection. The sitemap now includes four existing pages plus published entries. Admin routes are excluded from indexing.

Local SQLite data does not automatically migrate to PostgreSQL. Enter production content via the production admin dashboard or arrange a separate migration. Back up PostgreSQL regularly. Provider fees and plan limits depend on your account.

## 4. Tests

```powershell
.venv\Scripts\python.exe -m pip install httpx
.venv\Scripts\python.exe test_smoke.py
```

The test uses a temporary SQLite database and test-only credentials. It checks the public routes, original verification tag, admin authorization, CSRF, text escaping, CRUD/draft/publish for all three categories, detail pages, sitemap, image upload, and logout. It does not verify live hosting, PostgreSQL, or visual rendering in a real browser.

## 5. Project structure

- `app.py`: Python API, authentication, database access, server-rendered public pages, detail pages and sitemap.
- `templates/`: original public HTML plus the new admin interface.
- `public/`: original CSS, JS and assets plus admin CSS/JS. Existing public CSS is unchanged.
- `.env.example`: environment variable template.
- `test_smoke.py`: local automated smoke test.

## 6. Scope and privacy

No additional public sections or redesign were introduced. The original site uses social links and a floating contact widget, not a contact form; an inbox, contact form, separate services page, newsletter, and video upload are not included in this version. The existing AI assistant placeholder remains a placeholder. Review your public profile, contact information and uploaded images before deployment; avoid publishing personal phone numbers, home/school details, private accounts or other sensitive information. The original contact links are preserved as requested and can be replaced with appropriate public contact channels. The site's pre-existing SEO name/description choices are preserved in the templates; the postponed alias SEO work is not expanded here. Public listing grids still use client-side JavaScript, while homepage text and individual post pages are rendered server-side. Browser-level design parity and accessibility should be checked before publishing.
