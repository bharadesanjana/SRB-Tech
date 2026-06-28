from datetime import datetime
from bson import ObjectId
from passlib.context import CryptContext
from fastapi import HTTPException, status
from config.database import get_database
from models.user import UserCreate
from utils.jwt_handler import create_access_token

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


async def register_user(user_data: UserCreate) -> dict:
    """Register a new user."""
    db = get_database()
    # Check if email already exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    user_doc = {
        "name": user_data.name,
        "email": user_data.email,
        "password_hash": hash_password(user_data.password),
        "created_at": datetime.utcnow(),
    }
    result = await db.users.insert_one(user_doc)
    return {"id": str(result.inserted_id), "email": user_data.email, "name": user_data.name}


async def login_user(email: str, password: str) -> dict:
    """Authenticate user and return JWT token."""
    db = get_database()
    user = await db.users.find_one({"email": email})

    # Demo user fallback (for easy testing without DB)
    if not user and email == "admin@srbtech.com" and password == "admin123":
        demo_user = {
            "_id": ObjectId(),
            "name": "Admin User",
            "email": "admin@srbtech.com",
        }
        token = create_access_token({
            "user_id": str(demo_user["_id"]),
            "email": demo_user["email"],
            "name": demo_user["name"],
        })
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {"_id": str(demo_user["_id"]), "name": demo_user["name"], "email": demo_user["email"]},
        }

    if not user or not verify_password(password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    token = create_access_token({
        "user_id": str(user["_id"]),
        "email": user["email"],
        "name": user.get("name", ""),
    })
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "_id": str(user["_id"]),
            "name": user.get("name", ""),
            "email": user["email"],
        },
    }
