from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class JobCreate(BaseModel):
    source_url: str


class JobResponse(BaseModel):
    id: int
    source_url: str
    status: str

    class Config:
        from_attributes = True

class JobOut(BaseModel):
    id: int
    title: Optional[str]
    company: Optional[str]
    location: Optional[str]
    salary: Optional[str]
    summary: Optional[str]
    image_url: Optional[str] = None
    source_url: Optional[str] = None
    skills: Optional[str] = None
    created_at: datetime
    status: Optional[str]
    score: Optional[int] = None
    is_duplicate: Optional[bool] = None

    class Config:
        from_attributes = True


class JobDetail(JobOut):
    description: Optional[str]
    clean_description: Optional[str]
    category: Optional[str]