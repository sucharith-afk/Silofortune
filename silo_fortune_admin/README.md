# Silo Fortune — Admin Panel

**Branch:** `admin`  
**Deploys to:** `admin.silofortune.com`

## What's Here
- `admin/dashboard.html` — Role-based admin dashboard (super_admin / admin)
- `careers_admin/` — React app for HR: manage applicants and jobs
- FastAPI backend — Full CRUD + user management + audit logs

## Role Access
| Role | Access |
|------|--------|
| `admin` | Jobs, Blogs, Outlets, Events, Products, Applicants |
| `super_admin` | All of above + Users, Audit Logs, Contact Messages, Stats |

## Local Development
```bash
# Backend
pip install -r backend/requirements.txt
uvicorn backend.main:app --port 8003 --reload

# Careers Admin React app
cd careers_admin
npm install
npm start

# Admin dashboard
# Open admin/dashboard.html via Live Server (port 5500)
# Make sure API_BASE_URL in script points to http://127.0.0.1:8003
```

## Environment Variables (`.env`)
```
DATABASE_URL=           # Aiven PostgreSQL URL
SECRET_KEY=             # JWT secret
GOOGLE_CLIENT_ID=       # Google OAuth client ID
API_BASE_URL=           # https://admin.silofortune.com or http://127.0.0.1:8003 locally
ALLOWED_ORIGINS=        # https://admin.silofortune.com
PORT=8003
```

## CI/CD
Triggered on push to `admin` branch via `.github/workflows/deploy-admin.yml`.  
`careers_admin` React app is built before deploy.  
Add secrets to GitHub: `DATABASE_URL`, `SECRET_KEY`, `GOOGLE_CLIENT_ID`, `ADMIN_API_BASE_URL`.
