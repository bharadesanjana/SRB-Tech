from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    username: str  # email for OAuth2 form compatibility
    password: str


class UserResponse(UserBase):
    id: str = Field(alias="_id")
    created_at: Optional[datetime] = None

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True


class TokenData(BaseModel):
    user_id: str
    email: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict
