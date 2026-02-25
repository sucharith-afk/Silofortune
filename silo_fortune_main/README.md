# Silo Fortune — Main Website

**Deploys to:** `silofortune.com`  
**Tech stack:** Pure HTML + CSS + JS frontend · FastAPI backend · Aiven PostgreSQL

---

## Project Structure

```
silo_fortune_main/
├── index.html          # Home page
├── marketing.html      # Marketing / Products page (infinite carousel)
├── blogs.html          # Blog listing
├── blog-details.html   # Individual blog post view
├── developers.html     # Developers / Tech page
├── founders.html       # Founders / About page
├── hiring.html         # Hiring landing page (redirects to careers site)
├── contact.html        # Contact form
├── outlets.html        # Outlets / Distribution map
├── login.html          # Admin login page
├── apply.html          # Legacy apply page (now redirects to careers site)
├── job-details.html    # Job detail view
├── script.js           # All frontend logic (API calls, auth, sliders, forms)
├── styles.css          # Full design system
├── assets/             # Images (logos, product photos, banners)
└── backend/            # FastAPI backend for this site (subset of root /backend)
```

---

## Local Development

```bash
# From the project root: c:\Users\Think\Desktop\silo_fortune_web

# 1. Install Python dependencies
pip install -r backend/requirements.txt

# 2. Start the MAIN SITE server (serves HTML + API on port 8001)
python -m uvicorn backend.main:app --port 8001 --reload

# 3. Also start the CAREERS server (needed so Careers links work locally)
python -m uvicorn backend.main_careers:app --port 8002 --reload

# 4. Start the ADMIN server (Admin Dashboard)
python -m uvicorn backend.main_admin:app --port 8003 --reload
```

| Site | Local URL |
|---|---|
| Main site | http://127.0.0.1:8001 |
| Careers site | http://127.0.0.1:8002 |
| Admin site | http://127.0.0.1:8003 |
| API docs | http://127.0.0.1:8001/docs |

---

## URL Auto-Detection (script.js)

`script.js` automatically detects the environment for all cross-site links:

| Variable | Local Dev | Production |
|---|---|---|
| `API_BASE_URL` | `http://127.0.0.1:8001` | `https://silofortune.com` (origin) |
| `ADMIN_URL` | `http://127.0.0.1:8003` | `https://admin.silofortune.com` |
| `CAREERS_SITE_URL` | `http://127.0.0.1:8002` | `https://careers.silofortune.com` |

On every page load, `DOMContentLoaded` automatically rewrites all `careers.silofortune.com` anchors to the correct environment URL — **no code changes needed when deploying.**

---

## ⚠️ Hosting Checklist (read before deploying!)

### 1. Backend `.env` file
Update `silo_fortune_web/.env` (or set as env vars on the host):
```
DATABASE_URL=postgresql://...         # Aiven PostgreSQL connection string
SECRET_KEY=<strong-random-key>        # JWT signing secret (keep private!)
JWT_ALGORITHM=RS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
MAIN_BASE_URL=https://silofortune.com              # ← UPDATE for production
CAREERS_BASE_URL=https://careers.silofortune.com   # ← UPDATE for production
ADMIN_BASE_URL=https://admin.silofortune.com       # ← UPDATE for production
ALLOWED_ORIGINS=https://silofortune.com,https://careers.silofortune.com,https://admin.silofortune.com
UPLOADS_DIR=uploads
GOOGLE_CLIENT_ID=<your-google-client-id>
```

### 2. RSA Keys
The JWT auth uses RS256. Both keys must exist in the deployment:
```
private_key.pem   ← keep SECRET, never commit to git
public_key.pem    ← safe to include
```
> ⚡ These are already in `silo_fortune_main/` and `backend/`. Make sure they match.

### 3. Start the main server
```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8001
```
Point your web server (nginx/caddy) to proxy `silofortune.com → localhost:8001`.

### 4. Uploads folder
Make sure the `uploads/` directory exists and is writable:
```bash
mkdir -p uploads
chmod 755 uploads
```

### 5. CORS origins
The `ALLOWED_ORIGINS` in `.env` must include all three domains so the careers and admin sites can call the shared API.

### 6. GitHub secrets (for CI/CD)
Add these to your repo (`Settings → Secrets → Actions`):
- `DATABASE_URL`
- `SECRET_KEY`
- `GOOGLE_CLIENT_ID`
- `ALLOWED_ORIGINS`

---

## Pages & What They Do

| Page | Description | Key feature |
|---|---|---|
| `index.html` | Home / landing page | Hero, stats, products, blogs, CTA |
| `marketing.html` | Marketing & product showcase | Infinite auto-scroll product carousel |
| `blogs.html` | Blog listing | Fetches from `/api/blogs`, category filter |
| `blog-details.html` | Blog post detail | Loads single blog by URL param `?id=` |
| `developers.html` | Tech / Dev team page | Links to open positions on careers site |
| `founders.html` | About / Founders page | Team profiles, careers CTA |
| `hiring.html` | Hiring landing page | Showcases open roles, links to careers site |
| `contact.html` | Contact form | Submits to `/api/contact` |
| `outlets.html` | Outlets / Distribution | Loads from `/api/outlets`, interactive list |
| `login.html` | Admin login | Posts to `/auth/token`, redirects to admin |

---

## Key API Endpoints (served by this backend)

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/blogs` | Public | All blogs (supports `?category=`, `?exclude_category=`) |
| `GET` | `/api/blogs/{id}` | Public | Single blog post |
| `GET` | `/api/products` | Public | All products |
| `GET` | `/api/outlets` | Public | All outlets |
| `GET` | `/api/jobs` | Public | All jobs (from shared DB) |
| `POST` | `/api/contact` | Public | Submit contact message |
| `POST` | `/auth/token` | Public | Admin login |
| `POST` | `/auth/register` | Public | Register user |
| `GET` | `/api/analytics/stats` | Admin | Dashboard stats |

---

## Cross-Site Links

| From | To | How |
|---|---|---|
| Main site "Careers" | `careers.silofortune.com` | `script.js` rewrites href dynamically |
| Main site "Admin" | `admin.silofortune.com` | `ADMIN_URL` variable in `script.js` |
| Careers "← silofortune.com" | Main site | `MAIN_SITE_URL` in `careers.js` |

All links are **environment-aware** — they automatically use local ports during development and production domains when deployed.
