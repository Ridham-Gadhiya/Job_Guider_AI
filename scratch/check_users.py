from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.models.user import User

engine = create_engine(settings.DATABASE_URL)
Session = sessionmaker(bind=engine)
session = Session()
users = session.query(User).all()
print('DATABASE_URL=', settings.DATABASE_URL)
print('USERS:', len(users))
for u in users:
    print(u.id, u.email, repr(u.password)[:70])
