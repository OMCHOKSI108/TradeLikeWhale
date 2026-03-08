
import sys
import os

# Add root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.db_models import SessionLocal, User, engine, Base
from server.auth import pwd_context

def seed():
    print("🌱 Seeding User...")
    db = SessionLocal()
    
    # Ensure tables exist (redundant if app ran, but safe)
    Base.metadata.create_all(bind=engine)

    email = "omchoksi99@gmail.com"
    raw_pass = "sanskari"
    
    try:
        exists = db.query(User).filter(User.email == email).first()
        if exists:
            print(f"✅ User {email} already exists.")
            # Update password just in case
            if not pwd_context.verify(raw_pass, exists.hashed_password):
                print(f"🔄 Updating password for {email}...")
                exists.hashed_password = pwd_context.hash(raw_pass)
                db.commit()
                print("✅ Password updated.")
            return

        print(f"Creating user {email}...")
        hashed = pwd_context.hash(raw_pass)
        user = User(email=email, hashed_password=hashed)
        db.add(user)
        db.commit()
        print(f"✅ User {email} created successfully!")
        
    except Exception as e:
        print(f"❌ Error seeding: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
