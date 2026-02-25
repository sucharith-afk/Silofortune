from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile, Form, Query
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
import shutil
import os
import uuid
from datetime import datetime, timedelta

from . import models, schemas, auth, database

import logging

from dotenv import load_dotenv

# Resolve absolute path to this backend file's parent (silo_fortune_admin/)
_HERE = os.path.dirname(os.path.abspath(__file__))          # silo_fortune_admin/backend/
_APP_DIR = os.path.dirname(_HERE)                           # silo_fortune_admin/

load_dotenv(os.path.join(_APP_DIR, ".env"))  # load silo_fortune_admin/.env

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(_HERE, "app.log")),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI()

# CORS
allowed_origins_env = os.getenv("ALLOWED_ORIGINS")
if allowed_origins_env:
    origins = [o.strip() for o in allowed_origins_env.split(",")]
else:
    origins = [
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:8001",
        "http://localhost:8001",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount uploads directory — use root uploads/ if it exists, otherwise local
_root_uploads = os.path.join(_APP_DIR, "..", "uploads")
uploads_dir = os.getenv("UPLOADS_DIR", os.path.abspath(_root_uploads))
if not os.path.exists(uploads_dir):
    os.makedirs(uploads_dir)
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")

# Startup Event
# @app.on_event("startup")
# def startup_event():
#     models.Base.metadata.create_all(bind=database.engine)

# Dependency
get_db = database.get_db

API_BASE_URL = os.getenv("ADMIN_BASE_URL", "http://localhost:8003")


# --- Auth Routes ---
@app.post("/auth/token", response_model=schemas.Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # ... (login logic remains same)
    user = auth.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        # ... error handling ...
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Update last_login
    user.last_login = datetime.utcnow()
    db.commit()

    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    # Include role and full_name in token
    access_token = auth.create_access_token(
        data={"sub": user.email, "role": user.role, "full_name": user.full_name or "Administrator"}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/auth/verify", response_model=schemas.TokenData)
async def verify_token(current_user: models.User = Depends(auth.get_current_active_user)):
    return {"email": current_user.email, "role": current_user.role}

@app.post("/auth/register", response_model=schemas.Token)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    logger.info(f"Registration attempt for email: {user.email}")
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        logger.warning(f"Registration failed - Email already exists: {user.email}")
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    new_user = models.User(
        email=user.email,
        hashed_password=hashed_password,
        role="user", # Default role
        is_active=True,
        # full_name=user.full_name # Add this if model supports it, schema definitely does
        phone=user.phone if hasattr(user, 'phone') else None 
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Also append the user to the CSV file
    import csv
    from datetime import datetime
    csv_file_path = r"c:\Users\Think\Desktop\silo_fortune_web\users_202602231141.csv"
    try:
        with open(csv_file_path, mode="a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            created_at_str = new_user.created_at.strftime("%Y-%m-%d %H:%M:%S.%f") + " +0530" if getattr(new_user, "created_at", None) else datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S.%f") + " +0530"
            writer.writerow([
                str(new_user.id),
                new_user.email,
                new_user.hashed_password,
                getattr(new_user, "full_name", "") or "",
                new_user.phone if hasattr(new_user, 'phone') and new_user.phone else "",
                new_user.role,
                "true" if new_user.is_active else "false",
                "", # last_login
                created_at_str
            ])
    except Exception as e:
        logger.error(f"Failed to write registered user to CSV: {e}")
    
    access_token = auth.create_access_token(data={"sub": new_user.email, "role": new_user.role, "full_name": getattr(new_user, "full_name", "New User")})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/auth/google", response_model=schemas.Token)
async def google_login(login_data: schemas.GoogleLogin, db: Session = Depends(get_db)):
    # Verify token
    try:
        idinfo = auth.verify_google_token(login_data.credential)
    except Exception as e:
         raise HTTPException(status_code=401, detail=f"Invalid Google Token: {str(e)}")

    email = idinfo.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="Google account has no email")

    user = db.query(models.User).filter(models.User.email == email).first()
    
    if not user:
        # Create new user
        # Generate random secure password
        import secrets
        import string
        import csv
        alphabet = string.ascii_letters + string.digits
        password = ''.join(secrets.choice(alphabet) for i in range(20))
        hashed_password = auth.get_password_hash(password)
        
        user = models.User(
            email=email,
            hashed_password=hashed_password,
            full_name=idinfo.get("name"),
            role="user",
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        
        # Also append the user to the CSV file as requested
        csv_file_path = r"c:\Users\Think\Desktop\silo_fortune_web\users_202602231141.csv"
        try:
            with open(csv_file_path, mode="a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                
                # "id","email","hashed_password","full_name","phone","role","is_active","last_login","created_at"
                created_at_str = user.created_at.strftime("%Y-%m-%d %H:%M:%S.%f") + " +0530" if getattr(user, "created_at", None) else datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S.%f") + " +0530"
                
                writer.writerow([
                    str(user.id),
                    user.email,
                    user.hashed_password,
                    user.full_name or "",
                    user.phone if hasattr(user, 'phone') and user.phone else "",
                    user.role,
                    "true" if user.is_active else "false",
                    "", # last_login
                    created_at_str
                ])
        except Exception as e:
            logger.error(f"Failed to write Google user to CSV: {e}")
    
    # Create JWT
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.email, "role": user.role, "full_name": user.full_name},
        expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...), current_user: models.User = Depends(auth.get_current_active_user)):
    file_location = f"{uploads_dir}/{uuid.uuid4()}_{file.filename}"
    with open(file_location, "wb+") as file_object:
        shutil.copyfileobj(file.file, file_object)
    
    # Return relative URL
    return {"url": f"{API_BASE_URL}/uploads/{os.path.basename(file_location)}"}

# --- Super Admin Routes ---
@app.post("/api/users", response_model=schemas.User)
def create_admin_user(user: schemas.UserCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_super_admin)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    new_user = models.User(
        email=user.email,
        hashed_password=hashed_password,
        role="admin", # Explicitly creating an Admin
        phone=user.phone,
        is_active=True,
        full_name=user.full_name
    )
    db.add(new_user)
    
    # Audit Log
    audit = models.AuditLog(
        user_id=current_user.id,
        action="Created Admin",
        target_id=new_user.id
    )
    db.add(audit)
    
    db.commit()
    db.refresh(new_user)
    return new_user

@app.get("/api/users", response_model=List[schemas.User])
def read_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_super_admin)):
    users = db.query(models.User).offset(skip).limit(limit).all()
    return users

@app.delete("/api/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_super_admin)):
    user = db.query(models.User).filter(models.User.id == uuid.UUID(user_id)).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    
    db.delete(user)
    
    # Audit Log
    audit = models.AuditLog(
        user_id=current_user.id,
        action="Deleted User",
        target_id=uuid.UUID(user_id)
    )
    db.add(audit)

    db.commit()
    return

@app.get("/api/audit", response_model=List[schemas.AuditLog])
def read_audit_logs(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_super_admin)):
    logs = db.query(models.AuditLog).order_by(models.AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
    return logs

# --- Job Routes ---
# (Advanced filter versions defined below in Careers / Jobs API section)

# --- Applicant Routes ---
# ... (apply remains public)

from pydantic import BaseModel
from typing import Optional as Opt

class ApplicantStatusUpdate(BaseModel):
    status: str

class ApplicantPatch(BaseModel):
    status: Opt[str] = None
    technical_round: Opt[bool] = None
    hr_round: Opt[bool] = None
    is_verified: Opt[bool] = None

@app.get("/api/applicants", response_model=List[schemas.Applicant])
def read_applicants(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    applicants = db.query(models.Applicant).order_by(models.Applicant.applied_at.desc()).offset(skip).limit(limit).all()
    return applicants

@app.get("/api/applicants/{applicant_id}", response_model=schemas.Applicant)
def get_applicant(applicant_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    applicant = db.query(models.Applicant).filter(models.Applicant.id == applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=404, detail="Applicant not found")
    return applicant

@app.patch("/api/applications/{app_id}/status", response_model=schemas.Applicant)
def patch_application_status(app_id: int, patch: ApplicantPatch, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    """Update status, technical_round, hr_round, or is_verified on an application."""
    app_obj = db.query(models.Applicant).filter(models.Applicant.id == app_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")
    for field, value in patch.dict(exclude_none=True).items():
        setattr(app_obj, field, value)
    db.commit()
    db.refresh(app_obj)
    return app_obj

@app.put("/api/applicants/{applicant_id}/status", response_model=schemas.Applicant)
def update_applicant_status(applicant_id: int, status_update: ApplicantStatusUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    applicant = db.query(models.Applicant).filter(models.Applicant.id == applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=404, detail="Applicant not found")
    applicant.status = status_update.status
    db.commit()
    db.refresh(applicant)
    return applicant

@app.delete("/api/applicants/{applicant_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_applicant(applicant_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    applicant = db.query(models.Applicant).filter(models.Applicant.id == applicant_id).first()
    if applicant is None:
        raise HTTPException(status_code=404, detail="Applicant not found")
    db.delete(applicant)
    db.commit()
    return

# --- Blog Routes ---
@app.get("/api/blogs", response_model=List[schemas.Blog])
def read_blogs(category: Optional[str] = None, exclude_category: Optional[str] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    query = db.query(models.Blog)
    if category:
        query = query.filter(models.Blog.category == category)
    if exclude_category:
        query = query.filter(models.Blog.category != exclude_category)
    return query.order_by(models.Blog.created_at.desc()).offset(skip).limit(limit).all()

@app.post("/api/blogs", response_model=schemas.Blog)
def create_blog(blog: schemas.BlogCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    db_blog = models.Blog(**blog.dict())
    db.add(db_blog)
    db.commit()
    db.refresh(db_blog)
    return db_blog

@app.delete("/api/blogs/{blog_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_blog(blog_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    blog = db.query(models.Blog).filter(models.Blog.id == uuid.UUID(blog_id)).first()
    if blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")
    
    db.delete(blog)
    db.commit()
    return

@app.put("/api/blogs/{blog_id}", response_model=schemas.Blog)
def update_blog(blog_id: str, blog_update: schemas.BlogCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    db_blog = db.query(models.Blog).filter(models.Blog.id == uuid.UUID(blog_id)).first()
    if db_blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")
    
    for key, value in blog_update.dict().items():
        setattr(db_blog, key, value)
    
    db.commit()
    db.refresh(db_blog)
    return db_blog

@app.get("/api/blogs/{blog_id}", response_model=schemas.Blog)
def read_blog(blog_id: str, db: Session = Depends(get_db)):
    blog = db.query(models.Blog).filter(models.Blog.id == uuid.UUID(blog_id)).first()
    if blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")
    return blog

# --- Outlet Routes ---
@app.get("/api/outlets", response_model=List[schemas.Outlet])
def read_outlets(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    outlets = db.query(models.Outlet).offset(skip).limit(limit).all()
    return outlets

@app.post("/api/outlets", response_model=schemas.Outlet)
def create_outlet(outlet: schemas.OutletCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    db_outlet = models.Outlet(**outlet.dict())
    db.add(db_outlet)
    db.commit()
    db.refresh(db_outlet)
    return db_outlet

@app.delete("/api/outlets/{outlet_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_outlet(outlet_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    outlet = db.query(models.Outlet).filter(models.Outlet.id == uuid.UUID(outlet_id)).first()
    if outlet is None:
        raise HTTPException(status_code=404, detail="Outlet not found")
    
    db.delete(outlet)
    db.commit()
    return

@app.put("/api/outlets/{outlet_id}", response_model=schemas.Outlet)
def update_outlet(outlet_id: str, outlet_update: schemas.OutletCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    db_outlet = db.query(models.Outlet).filter(models.Outlet.id == uuid.UUID(outlet_id)).first()
    if db_outlet is None:
        raise HTTPException(status_code=404, detail="Outlet not found")
    
    for key, value in outlet_update.dict().items():
        setattr(db_outlet, key, value)
    
    db.commit()
    db.refresh(db_outlet)
    return db_outlet

# --- Contact Routes ---
@app.post("/api/contact", response_model=schemas.ContactMessage)
def create_contact_message(message: schemas.ContactMessageCreate, db: Session = Depends(get_db)):
    db_message = models.ContactMessage(**message.dict())
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    # Email notification logic could be added here later
    return db_message

@app.get("/api/contact", response_model=List[schemas.ContactMessage])
def read_contact_messages(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    messages = db.query(models.ContactMessage).order_by(models.ContactMessage.created_at.desc()).offset(skip).limit(limit).all()
    return messages

# --- Product Routes ---
@app.get("/api/products", response_model=List[schemas.Product])
def read_products(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    products = db.query(models.Product).order_by(models.Product.created_at.asc()).offset(skip).limit(limit).all()
    return products

@app.post("/api/products", response_model=schemas.Product)
def create_product(product: schemas.ProductCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    db_product = models.Product(**product.dict())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

# --- ProductKS Routes (Separate purpose) ---
@app.get("/api/products-ks", response_model=List[schemas.ProductKS])
def read_products_ks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    products = db.query(models.ProductKS).order_by(models.ProductKS.created_at.asc()).offset(skip).limit(limit).all()
    return products

@app.put("/api/products/{product_id}", response_model=schemas.Product)
def update_product(product_id: str, product_update: schemas.ProductCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    db_product = db.query(models.Product).filter(models.Product.id == uuid.UUID(product_id)).first()
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    
    for key, value in product_update.dict().items():
        setattr(db_product, key, value)
    
    db.commit()
    db.refresh(db_product)
    return db_product

@app.delete("/api/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    db_product = db.query(models.Product).filter(models.Product.id == uuid.UUID(product_id)).first()
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    
    db.delete(db_product)
    db.commit()
    return

@app.get("/api/analytics/stats")
async def read_stats(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    def get_count(model):
        try:
            return db.query(model).count()
        except Exception as e:
            logger.warning(f"Error counting {model.__tablename__}: {e}")
            return None

    return {
        "jobs": get_count(models.Job),
        "applicants": get_count(models.Applicant),
        "blogs": get_count(models.Blog),
        "outlets": get_count(models.Outlet),
        "products": get_count(models.Product),
        "users": get_count(models.User) if current_user.role == "super_admin" else 0
    }

# --- Careers / Jobs API ---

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
        # Simple case-insensitive search on title
        normalized_search = search.replace(" ", "")
        query = query.filter(models.Job.title.ilike(f"%{search}%"))
    
    if type and type != "All":
        query = query.filter(models.Job.type == type)
    
    if experience and experience != "All":
        query = query.filter(models.Job.experience == experience)
        
    if category and category != "All":
        query = query.filter(models.Job.category == category)
    
    jobs = query.order_by(models.Job.created_at.desc()).all()
    return jobs

@app.post("/api/jobs", response_model=schemas.Job)
def create_job(job: schemas.JobCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    new_job = models.Job(**job.dict())
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    return new_job

@app.put("/api/jobs/{job_id}", response_model=schemas.Job)
def update_job(job_id: uuid.UUID, job_update: schemas.JobCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    job = db.query(models.Job).filter(models.Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    for key, value in job_update.dict().items():
        setattr(job, key, value)
    
    db.commit()
    db.refresh(job)
    return job

@app.delete("/api/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: uuid.UUID, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    job = db.query(models.Job).filter(models.Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    db.delete(job)
    db.commit()
    return

@app.post("/api/apply")
async def apply_job(
    jobId: str = Form(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    location: str = Form(...),
    pincode: Optional[str] = Form(None),
    qualification: Optional[str] = Form(None),
    gender: Optional[str] = Form(None),
    tech_stack: Optional[str] = Form(None),
    applicant_experience: Optional[str] = Form(None),
    current_salary: Optional[str] = Form(None),
    expected_salary: Optional[str] = Form(None),
    joining_date: Optional[str] = Form(None),
    projects_github: Optional[str] = Form(None),
    address: Optional[str] = Form(None),
    linkedin: Optional[str] = Form(None),
    portfolio: Optional[str] = Form(None),
    resume: UploadFile = File(...),
    cover_letter: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    # Check for duplicate
    existing = db.query(models.Applicant).filter(models.Applicant.email == email, models.Applicant.job_id == jobId).first()
    if existing:
        raise HTTPException(status_code=400, detail="You have already applied for this position.")

    # Save Resume
    resume_filename = f"{uuid.uuid4()}_{resume.filename}"
    resume_path = os.path.join(uploads_dir, resume_filename)
    with open(resume_path, "wb+") as buffer:
        shutil.copyfileobj(resume.file, buffer)
    resume_link = f"{API_BASE_URL}/uploads/{resume_filename}"
    
    # Save Cover Letter
    cover_letter_link = None
    if cover_letter:
        cl_filename = f"{uuid.uuid4()}_{cover_letter.filename}"
        cl_path = os.path.join(uploads_dir, cl_filename)
        with open(cl_path, "wb+") as buffer:
            shutil.copyfileobj(cover_letter.file, buffer)
        cover_letter_link = f"{API_BASE_URL}/uploads/{cl_filename}"

    # Create Applicant
    new_application = models.Applicant(
        job_id=jobId,
        name=f"{first_name} {last_name}",
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        location=location,
        pincode=pincode,
        qualification=qualification,
        gender=gender,
        tech_stack=tech_stack,
        applicant_experience=applicant_experience,
        current_salary=current_salary,
        expected_salary=expected_salary,
        joining_date=joining_date,
        projects_github=projects_github,
        address=address,
        linkedin=linkedin,
        portfolio=portfolio,
        resume_link=resume_link,
        cover_letter=cover_letter_link,
        status="Applied"
    )
    
    db.add(new_application)
    db.commit()
    db.refresh(new_application)
    
    return {"message": "Application submitted successfully", "applicationId": new_application.id}

# --- Event API ---

@app.get("/api/events", response_model=List[schemas.Event])
def read_events(db: Session = Depends(get_db)):
    events = db.query(models.Event).order_by(models.Event.date.desc()).all()
    return events

@app.post("/api/events", response_model=schemas.Event)
def create_event(event: schemas.EventCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    new_event = models.Event(**event.dict())
    db.add(new_event)
    db.commit()
    db.refresh(new_event)
    return new_event

@app.put("/api/events/{event_id}", response_model=schemas.Event)
def update_event(event_id: uuid.UUID, event_update: schemas.EventCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    event = db.query(models.Event).filter(models.Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    for key, value in event_update.dict().items():
        setattr(event, key, value)
    
    db.commit()
    db.refresh(event)
    return event

@app.delete("/api/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: uuid.UUID, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    event = db.query(models.Event).filter(models.Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    db.delete(event)
    db.commit()
    return

@app.post("/api/register-event", response_model=schemas.EventRegistration)
def register_event(registration: schemas.EventRegistrationCreate, db: Session = Depends(get_db)):
    # Check if event exists
    event = db.query(models.Event).filter(models.Event.id == registration.event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    new_registration = models.EventRegistration(**registration.dict())
    db.add(new_registration)
    db.commit()
    db.refresh(new_registration)
    return new_registration

@app.get("/api/event-registrations", response_model=List[schemas.EventRegistration])
def read_event_registrations(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    registrations = db.query(models.EventRegistration).order_by(models.EventRegistration.created_at.desc()).all()
    return registrations

# --- Applications API (Admin) ---

@app.get("/api/applications", response_model=List[schemas.Applicant])
def read_applications(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin)):
    applications = db.query(models.Applicant).order_by(models.Applicant.applied_at.desc()).all()
    return applications

# Mount the silo_fortune_admin/ folder to serve HTML/CSS/JS
# Works whether run from project root or from inside silo_fortune_admin/
app.mount("/", StaticFiles(directory=_APP_DIR, html=True), name="static")
