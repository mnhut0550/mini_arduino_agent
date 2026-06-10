"""
Seed default admin account.
Usage: python -m backend.seed
"""
import uuid
import bcrypt
from backend.Server.core.models import SessionLocal, User


BCRYPT_ROUNDS = 12

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode()


def seed():
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.username == "admin").first()
        if existing:
            print("⚠️  Admin account already exists, skipping.")
            return

        admin = User(
            user_id=uuid.uuid4(),
            username="admin",
            email="admin@localhost",
            hashed_password=hash_password("admin123"),
            is_active=True,
            is_verified=True,
            plan_type="FREE",
        )
        db.add(admin)
        db.commit()
        print("✅ Admin account created: username=admin, password=admin123")
    except Exception as e:
        db.rollback()
        print(f"❌ Seed failed: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
