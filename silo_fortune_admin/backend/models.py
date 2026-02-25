import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    role = Column(String, default="user") # 'super_admin', 'admin', 'user'
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    action = Column(String, nullable=False) # e.g. "Deleted Job", "Created Admin"
    target_id = Column(UUID(as_uuid=True), nullable=True) # ID of the object affected
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String, nullable=False)
    department = Column(String, nullable=True)
    location = Column(String, nullable=False)
    type = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    requirements = Column(Text, nullable=True)
    experience = Column(String, nullable=True)
    category = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Applicant(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=True)
    job = relationship("Job")
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    resume_link = Column(String, nullable=False)
    status = Column(String, default="applied")
    is_verified = Column(Boolean, default=False)
    technical_round = Column(Boolean, default=False)
    hr_round = Column(Boolean, default=False)
    qualification = Column(String, nullable=True)
    pincode = Column(String, nullable=True)
    location = Column(String, nullable=True)
    
    # New fields for Careers Page
    linkedin = Column(String, nullable=True)
    portfolio = Column(String, nullable=True)
    gender = Column(String, nullable=True)
    tech_stack = Column(String, nullable=True)
    applicant_experience = Column(String, nullable=True)
    current_salary = Column(String, nullable=True)
    expected_salary = Column(String, nullable=True)
    joining_date = Column(String, nullable=True)
    projects_github = Column(String, nullable=True)
    cover_letter = Column(String, nullable=True) # Link to file
    address = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)

    applied_at = Column(DateTime(timezone=True), server_default=func.now())

class Blog(Base):
    __tablename__ = "blogs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String, nullable=False)
    excerpt = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    author = Column(String, default="Silo Fortune Team")
    category = Column(String, default="General")
    image_emoji = Column(String, default="📝") # e.g. 🐄, 🤖
    image_url = Column(String, nullable=True) # URL to uploaded image
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
class Outlet(Base):
    __tablename__ = "outlets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    region = Column(String, nullable=False)
    pincode = Column(String, nullable=False)
    contact = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
class ContactMessage(Base):
    __tablename__ = "contact_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ProductKS(Base):
    __tablename__ = "products_ks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_name = Column(String, nullable=False)
    image_path = Column(String, nullable=True)
    ordering_link = Column(String, nullable=True)
    about_product = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Product(Base):
    __tablename__ = "products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    image_url = Column(String, nullable=True) # Optional URL or path
    product_link = Column(String, nullable=True) # Redirect link
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String, nullable=False)
    image_url = Column(String, nullable=True)
    date = Column(String, nullable=False)  # stored as varchar in DB
    location = Column(String, nullable=False)
    total_tickets = Column(Integer, nullable=False)
    price = Column(Integer, default=0)
    description = Column(Text, nullable=True)
    status = Column(String, default="Upcoming")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class EventRegistration(Base):
    __tablename__ = "event_registrations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(Integer, ForeignKey("events.id"))
    event_title = Column(String, nullable=False)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    ticket_count = Column(String, default="1")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
