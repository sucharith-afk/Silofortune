from sqlalchemy.orm import Session
from backend.database import SessionLocal, engine
from backend import models, auth
import argparse

models.Base.metadata.create_all(bind=engine)

def create_super_admin(email, password, phone=None):
    db = SessionLocal()
    try:
        # Check if user exists
        user = db.query(models.User).filter(models.User.email == email).first()
        if user:
            print(f"User with email {email} already exists. Updating password...")
            user.hashed_password = auth.get_password_hash(password)
            user.role = "super_admin"
            db.commit()
            return

        hashed_password = auth.get_password_hash(password)
        new_user = models.User(
            email=email,
            hashed_password=hashed_password,
            role="super_admin",
            phone=phone,
            is_active=True
        )
        db.add(new_user)
        db.commit()
        print(f"Super Admin created successfully: {email}")
        
    except Exception as e:
        print(f"Error creating super admin: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a Super Admin user")
    parser.add_argument("--email", required=True, help="Email address")
    parser.add_argument("--password", required=True, help="Password")
    parser.add_argument("--phone", help="Phone number (optional)")
    
    args = parser.parse_args()
    create_super_admin(args.email, args.password, args.phone)
