from sqlalchemy import Column, Integer, String, Text
from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    skills = Column(Text)        # comma-separated
    preferences = Column(Text)   # category/interests
    email = Column(String, unique=True)
    password = Column(String) 
