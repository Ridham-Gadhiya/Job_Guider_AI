from app.db.database import SessionLocal
from app.models.job import Job

db = SessionLocal()
print("Total jobs:", db.query(Job).count())
print("Completed jobs:", db.query(Job).filter(Job.status == "completed").count())
print("Completed & NOT duplicate:", db.query(Job).filter(Job.status == "completed", Job.is_duplicate == False).count())
print("Completed & IS NULL:", db.query(Job).filter(Job.status == "completed", Job.is_duplicate == None).count())
