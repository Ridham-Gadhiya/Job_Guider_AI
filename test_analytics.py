from fastapi.encoders import jsonable_encoder
from app.db.database import SessionLocal
from app.api.routes.admin_analytics import (
    jobs_per_source,
    processing_stats,
    top_skills,
    user_activity_stats,
    jobs_per_day,
    failure_stats,
    generate_insights
)

db = SessionLocal()

print("Testing jsonable_encoder on jobs_per_source...")
try:
    jsonable_encoder(jobs_per_source(db))
    print("Success")
except Exception as e:
    print("Error:", e)

print("Testing jsonable_encoder on jobs_per_day...")
try:
    jsonable_encoder(jobs_per_day(db))
    print("Success")
except Exception as e:
    print("Error:", e)

print("Testing jsonable_encoder on failure_stats...")
try:
    jsonable_encoder(failure_stats(db))
    print("Success")
except Exception as e:
    print("Error:", e)

print("Testing jsonable_encoder on top_skills...")
try:
    jsonable_encoder(top_skills(db))
    print("Success")
except Exception as e:
    print("Error:", e)
