from pydantic import BaseModel
from typing import Optional


class UserCreate(BaseModel):
    name: str
    skills: str
    preferences: Optional[str] = None


class UserOut(BaseModel):
    id: int
    name: str
    skills: str
    preferences: Optional[str]

    class Config:
        from_attributes = True

class UserSignup(BaseModel):
    name: str
    email: str
    password: str
    skills: str


class UserLogin(BaseModel):
    email: str
    password: str