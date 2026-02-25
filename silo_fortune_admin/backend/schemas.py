from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List, Union
from datetime import datetime
from uuid import UUID

# User Schemas
class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    full_name: Optional[str] = None
    password: str
    phone: Optional[str] = None

class GoogleLogin(BaseModel):
    credential: str

class User(UserBase):
    id: Union[str, int, UUID]
    is_active: bool
    role: str
    phone: Optional[str] = None
    last_login: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True

# Audit Log Schemas
class AuditLogBase(BaseModel):
    action: str
    target_id: Optional[UUID] = None

class AuditLog(AuditLogBase):
    id: Union[str, int, UUID]
    user_id: UUID
    timestamp: datetime

    class Config:
        from_attributes = True

# Job Schemas
class JobBase(BaseModel):
    title: str
    department: Optional[str] = None
    location: str
    type: str
    description: Optional[str] = None
    requirements: Optional[str] = None
    experience: Optional[str] = None
    category: Optional[str] = None

class JobCreate(JobBase):
    pass

class Job(JobBase):
    id: Union[str, int, UUID]
    created_at: datetime

    class Config:
        from_attributes = True

# Applicant Schemas
class ApplicantBase(BaseModel):
    name: str
    email: EmailStr
    phone: str
    job_id: Union[str, int, UUID, None] = None

class ApplicantCreate(ApplicantBase):
    resume_link: str
    
    # New fields
    linkedin: Optional[str] = None
    portfolio: Optional[str] = None
    gender: Optional[str] = None
    tech_stack: Optional[str] = None
    applicant_experience: Optional[str] = None
    current_salary: Optional[str] = None
    expected_salary: Optional[str] = None
    joining_date: Optional[str] = None
    projects_github: Optional[str] = None
    cover_letter: Optional[str] = None
    address: Optional[str] = None
    qualification: Optional[str] = None
    pincode: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None

class Applicant(ApplicantBase):
    id: Union[str, int, UUID]
    resume_link: str
    status: str = "applied"
    is_verified: Optional[bool] = False
    technical_round: Optional[bool] = False
    hr_round: Optional[bool] = False
    qualification: Optional[str] = None
    pincode: Optional[str] = None
    applied_at: Optional[datetime] = None
    job: Optional[Job] = None
    location: Optional[str] = None
    
    # New fields
    linkedin: Optional[str] = None
    portfolio: Optional[str] = None
    gender: Optional[str] = None
    tech_stack: Optional[str] = None
    applicant_experience: Optional[str] = None
    current_salary: Optional[str] = None
    expected_salary: Optional[str] = None
    joining_date: Optional[str] = None
    projects_github: Optional[str] = None
    cover_letter: Optional[str] = None
    address: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None

    @field_validator('is_verified', 'technical_round', 'hr_round', mode='before')
    @classmethod
    def coerce_bool_fields(cls, v):
        if v is None:
            return False
        if isinstance(v, bool):
            return v
        try:
            return bool(int(str(v)))
        except (ValueError, TypeError):
            return str(v).lower() in ('true', '1', 'yes', 't')

    class Config:
        from_attributes = True

# Event Schemas
class EventBase(BaseModel):
    title: str
    image_url: Optional[str] = None
    date: str                        # stored as varchar in DB e.g. '2026-03-15'
    location: str
    total_tickets: Union[str, int]   # integer in DB
    price: Union[str, int] = 0       # integer in DB
    description: Optional[str] = None
    status: str = "Upcoming"

class EventCreate(EventBase):
    pass

class Event(EventBase):
    id: Union[str, int, UUID]
    created_at: datetime
    
    class Config:
        from_attributes = True

class EventRegistrationBase(BaseModel):
    event_id: Union[str, int, UUID]
    event_title: str
    name: str
    email: EmailStr
    phone: str
    ticket_count: str = "1"

class EventRegistrationCreate(EventRegistrationBase):
    pass

class EventRegistration(EventRegistrationBase):
    id: Union[str, int, UUID]
    created_at: datetime

    class Config:
        from_attributes = True

# Token Schema
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

# Blog Schemas
class BlogBase(BaseModel):
    title: str
    excerpt: str
    content: str
    author: Optional[str] = "Silo Fortune Team"
    category: Optional[str] = "General"
    image_emoji: Optional[str] = "📝"
    image_url: Optional[str] = None

class BlogCreate(BlogBase):
    pass

class Blog(BlogBase):
    id: Union[str, int, UUID]
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True
# Outlet Schemas
class OutletBase(BaseModel):
    name: str
    region: str
    pincode: str
    contact: str
    is_active: Optional[bool] = True

class OutletCreate(OutletBase):
    pass

class Outlet(OutletBase):
    id: Union[str, int, UUID]
    created_at: datetime

    class Config:
        from_attributes = True
# Contact Message Schemas
class ContactMessageBase(BaseModel):
    name: str
    email: EmailStr
    subject: str
    message: str

class ContactMessageCreate(ContactMessageBase):
    pass

class ContactMessage(ContactMessageBase):
    id: Union[str, int, UUID]
    created_at: datetime

    class Config:
        from_attributes = True

# Product Schemas
class ProductBase(BaseModel):
    name: str
    image_url: Optional[str] = None
    product_link: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = True

class ProductCreate(ProductBase):
    pass

class Product(ProductBase):
    id: Union[str, int, UUID]
    created_at: datetime

    class Config:
        from_attributes = True

# ProductKS Schemas (Separate purpose)
class ProductKSBase(BaseModel):
    product_name: str
    image_path: Optional[str] = None
    ordering_link: Optional[str] = None
    about_product: Optional[str] = None

class ProductKS(ProductKSBase):
    id: Union[str, int, UUID]
    created_at: datetime

    class Config:
        from_attributes = True
