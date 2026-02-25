"""
main.py — silo_fortune_main branch
Serves: silofortune.com
Exposes ONLY public-facing routes: blogs, products, outlets, events, contact, jobs (read-only).
No admin write routes.
"""

from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile, Form, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import uuid
from datetime import datetime, timedelta

from . import models, schemas, auth, database

import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("backend/app.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Silo Fortune — Public API")

# CORS
allowed_origins_env = os.getenv("ALLOWED_ORIGINS")
if allowed_origins_env:
    origins = [o.strip() for o in allowed_origins_env.split(",")]
else:
    origins = ["http://127.0.0.1:5500", "http://localhost:5500"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploads
uploads_dir = os.getenv("UPLOADS_DIR", "uploads")
if not os.path.exists(uploads_dir):
    os.makedirs(uploads_dir)
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")

get_db = database.get_db
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8001")


# Serve shared assets — images live in silo_fortune_main/assets/assets/
_backend_dir = os.path.dirname(os.path.abspath(__file__))  # …/silo_fortune_main/backend
ROOT_ASSETS = os.path.join(_backend_dir, "..", "assets", "assets")   # …/silo_fortune_main/assets/assets/
if not os.path.exists(ROOT_ASSETS):
    # Fallback: one level up without double-assets
    ROOT_ASSETS = os.path.join(_backend_dir, "..", "assets")
if os.path.exists(ROOT_ASSETS):
    app.mount("/assets", StaticFiles(directory=ROOT_ASSETS), name="assets")
    logger.info(f"Serving /assets from {ROOT_ASSETS}")
else:
    logger.warning(f"Assets directory not found: {ROOT_ASSETS}")


# --- Auth Routes (must be before static mount) ---
@app.post("/auth/token", response_model=schemas.Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = auth.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user.last_login = datetime.utcnow()
    db.commit()
    access_token = auth.create_access_token(
        data={"sub": user.email, "role": user.role, "full_name": user.full_name or ""},
        expires_delta=timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/auth/verify", response_model=schemas.TokenData)
async def verify_token(current_user: models.User = Depends(auth.get_current_active_user)):
    return {"email": current_user.email, "role": current_user.role}

@app.post("/auth/register", response_model=schemas.Token)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    new_user = models.User(
        email=user.email,
        hashed_password=auth.get_password_hash(user.password),
        role="user",
        is_active=True,
        phone=user.phone if hasattr(user, 'phone') else None
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    access_token = auth.create_access_token(data={"sub": new_user.email, "role": new_user.role, "full_name": new_user.full_name or ""})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/auth/google", response_model=schemas.Token)
async def google_login(login_data: schemas.GoogleLogin, db: Session = Depends(get_db)):
    try:
        idinfo = auth.verify_google_token(login_data.credential)
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid Google Token: {str(e)}")
    email = idinfo.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="Google account has no email")
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        import secrets, string
        password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(20))
        user = models.User(email=email, hashed_password=auth.get_password_hash(password), full_name=idinfo.get("name"), role="user", is_active=True)
        db.add(user)
        db.commit()
        db.refresh(user)
    access_token = auth.create_access_token(
        data={"sub": user.email, "role": user.role, "full_name": user.full_name},
        expires_delta=timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}

# --- Public Blogs ---
@app.get("/api/blogs", response_model=List[schemas.Blog])
def read_blogs(category: Optional[str] = None, exclude_category: Optional[str] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    query = db.query(models.Blog)
    if category:
        query = query.filter(models.Blog.category == category)
    if exclude_category:
        query = query.filter(models.Blog.category != exclude_category)
    return query.order_by(models.Blog.created_at.desc()).offset(skip).limit(limit).all()

@app.get("/api/blogs/{blog_id}", response_model=schemas.Blog)
def read_blog(blog_id: str, db: Session = Depends(get_db)):
    blog = db.query(models.Blog).filter(models.Blog.id == uuid.UUID(blog_id)).first()
    if blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")
    return blog


# --- Public Products ---
@app.get("/api/products", response_model=List[schemas.Product])
def read_products(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(models.Product).filter(models.Product.is_active == True).order_by(models.Product.created_at.asc()).offset(skip).limit(limit).all()

@app.get("/api/products-ks", response_model=List[schemas.ProductKS])
def read_products_ks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(models.ProductKS).order_by(models.ProductKS.created_at.asc()).offset(skip).limit(limit).all()


# --- Public Outlets ---
@app.get("/api/outlets", response_model=List[schemas.Outlet])
def read_outlets(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(models.Outlet).filter(models.Outlet.is_active == True).offset(skip).limit(limit).all()


# --- Public Events ---
@app.get("/api/events", response_model=List[schemas.Event])
def read_events(db: Session = Depends(get_db)):
    return db.query(models.Event).order_by(models.Event.date.desc()).all()

@app.post("/api/register-event", response_model=schemas.EventRegistration)
def register_event(registration: schemas.EventRegistrationCreate, db: Session = Depends(get_db)):
    event = db.query(models.Event).filter(models.Event.id == registration.event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    new_registration = models.EventRegistration(**registration.dict())
    db.add(new_registration)
    db.commit()
    db.refresh(new_registration)
    return new_registration


# --- Public Jobs (read-only listing) ---
@app.get("/api/jobs", response_model=List[schemas.Job])
def read_jobs(
    search: Optional[str] = None,
    type: Optional[str] = None,
    experience: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Job)
    if search:
        query = query.filter(models.Job.title.ilike(f"%{search}%"))
    if type and type != "All":
        query = query.filter(models.Job.type == type)
    if experience and experience != "All":
        query = query.filter(models.Job.experience == experience)
    if category and category != "All":
        query = query.filter(models.Job.category == category)
    return query.order_by(models.Job.created_at.desc()).all()


# --- Public Contact ---
@app.post("/api/contact")
def submit_contact(name: str = Form(...), email: str = Form(...), subject: str = Form(...), message: str = Form(...), db: Session = Depends(get_db)):
    msg = models.ContactMessage(name=name, email=email, subject=subject, message=message)
    db.add(msg)
    db.commit()
    return {"message": "Message received. We'll get back to you soon!"}


# Serve frontend assets at root
from fastapi.responses import FileResponse, RedirectResponse

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Redirect /careers/* → correct careers site (local: port 8002, production: careers.silofortune.com)
CAREERS_BASE_URL = os.getenv("CAREERS_BASE_URL", "http://127.0.0.1:8002")

@app.get("/careers")
@app.get("/careers/")
@app.get("/careers/{catchall:path}")
def redirect_careers(catchall: str = ""):
    return RedirectResponse(url=f"{CAREERS_BASE_URL}/")

# Serve the static files from the parent directory
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
