from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from models.user import UserCreate
from services.auth_service import register_user, login_user
from utils.jwt_handler import get_current_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", status_code=201)
async def register(user_data: UserCreate):
    """Register a new user account."""
    user = await register_user(user_data)
    return {"message": "User registered successfully", "user": user}


@router.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Login with email and password, returns JWT token."""
    return await login_user(form_data.username, form_data.password)


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    """Get current user profile from JWT token."""
    return current_user
