# Silo Fortune — Careers Portal

**Deploys to:** `careers.silofortune.com`  
**Tech stack:** Pure HTML + CSS + JS frontend · FastAPI backend · Aiven PostgreSQL

---

## Project Structure

```
silo_fortune_careers/
├── index.html       # Careers home page
├── jobs.html        # Job listings (search + filter)
├── apply.html       # Job application form
├── events.html      # Recruitment events
├── login.html       # Candidate login / register
├── style.css        # Full design system (glassmorphism, animations)
├── careers.js       # Shared JS utilities (auth, toasts, navbar, URL config)
└── backend/         # FastAPI app (subset of root /backend)
```

---

## Local Development

```bash
# From the project root: c:\Users\Think\Desktop\silo_fortune_web

# 1. Install Python dependencies
pip install -r backend/requirements.txt

# 2. Start the CAREERS server (serves HTML + API on port 8002)
python -m uvicorn backend.main_careers:app --port 8002 --reload

# 3. Start the MAIN SITE server (needed for the "← silofortune.com" back button)
python -m uvicorn backend.main:app --port 8001 --reload
```

| Site | Local URL |
|---|---|
| Careers site | http://127.0.0.1:8002 |
| Main site | http://127.0.0.1:8001 |
| API docs | http://127.0.0.1:8002/docs |

---

## URL Auto-Detection (careers.js)

`careers.js` automatically detects the environment and sets URLs for:

| Variable | Local Dev | Production |
|---|---|---|
| `API_BASE_URL` | `http://127.0.0.1:8002` | `https://careers.silofortune.com` |
| `MAIN_SITE_URL` | `http://127.0.0.1:8001` | `https://silofortune.com` |

**No code changes needed when deploying** — the scripts detect `window.location.hostname` automatically.

---

## ⚠️ Hosting Checklist (read before deploying!)

When you host this on a server, go through this checklist:

### 1. Backend `.env` file
Update `silo_fortune_web/.env` (or set as environment variables on the host):
```
DATABASE_URL=postgresql://...          # Aiven PostgreSQL connection string
SECRET_KEY=<strong-random-key>         # JWT signing secret (keep private!)
JWT_ALGORITHM=RS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
CAREERS_BASE_URL=https://careers.silofortune.com   # ← UPDATE for production
MAIN_BASE_URL=https://silofortune.com              # ← UPDATE for production
ADMIN_BASE_URL=https://admin.silofortune.com       # ← UPDATE for production
ALLOWED_ORIGINS=https://careers.silofortune.com,https://silofortune.com,https://admin.silofortune.com
UPLOADS_DIR=uploads
GOOGLE_CLIENT_ID=<your-google-client-id>
```

### 2. Start the career server
```bash
python -m uvicorn backend.main_careers:app --host 0.0.0.0 --port 8002
```
Point your web server (nginx/caddy) to proxy `careers.silofortune.com → localhost:8002`.

### 3. Uploads folder
Make sure the `uploads/` directory exists and is writable (resumes get saved here):
```bash
mkdir -p uploads
chmod 755 uploads
```

### 4. CORS origins
The `ALLOWED_ORIGINS` in `.env` must include every domain that will call the API (main site, admin, careers).

### 5. Database tables
The Aiven PostgreSQL DB must have these tables (they already exist in production):

| Table | ID type | Notes |
|---|---|---|
| `jobs` | `integer` (auto-increment) | Job listings |
| `applications` | `integer` (auto-increment) | Candidate applications |
| `events` | `integer` (auto-increment) | Recruitment events. `date` stored as `varchar`, `price`/`total_tickets` as `integer` |
| `event_registrations` | `integer` (auto-increment) | Event sign-ups |
| `users` | `uuid` | Candidate accounts |
| `blogs` | `uuid` | Blog posts |
| `outlets` | `uuid` | Outlet locations |
| `products` | `uuid` | Products |

> ⚡ **Important:** The `events` table uses `integer` for `price` and `total_tickets`, and `varchar` for `date` — this is different from what the SQLAlchemy model originally expected. The models have been corrected to match.

### 6. GitHub secrets (for CI/CD)
Add these secrets to your GitHub repo (`Settings → Secrets → Actions`):
- `DATABASE_URL`
- `SECRET_KEY`
- `GOOGLE_CLIENT_ID`
- `ALLOWED_ORIGINS`

---

## Key API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/jobs` | Public | List jobs (supports `?search=`, `?category=`, `?type=`, `?experience=`) |
| `POST` | `/api/apply` | Public | Submit a job application (multipart form with resume PDF) |
| `GET` | `/api/events` | Public | List recruitment events |
| `POST` | `/api/register-event` | Public | Register for an event |
| `POST` | `/auth/register` | Public | Register new candidate |
| `POST` | `/auth/token` | Public | Login (returns JWT) |
| `GET` | `/auth/verify` | Bearer token | Verify JWT |

---

## Cross-Site Links

- **Main site → Careers:** All "Careers" links in `silo_fortune_main` point to `https://careers.silofortune.com`
- **Careers → Main site:** Every careers page navbar has a `← silofortune.com` back button (auto-wired via `careers.js`)
