"""Idempotent database seed script for local development and demos.

Usage (from backend/):
    python -m app.db.seed
"""
import os

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models.job import Job
from app.models.job_analytics import JobAnalytics
from app.models.user import User
from app.models.user_activity import UserActivity
from app.models.user_saved_job import UserSavedJob
from services.image.generator import generate_image
from services.nlp.processor import process_text

DEMO_JOBS = [
    {
        "title": "Senior Python Backend Engineer",
        "company": "Stripe",
        "location": "Remote, India",
        "salary": "INR 24,00,000 - 36,00,000 / year",
        "source": "LinkedIn",
        "source_url": "https://www.linkedin.com/jobs/view/demo-python-backend-1",
        "description": (
            "We are hiring a Full-time Senior Python Backend Engineer to build reliable payment APIs. "
            "Required skills: Python, FastAPI, PostgreSQL, Redis, Docker, Kubernetes, AWS, microservices, REST API. "
            "Remote-first role with strong focus on observability, testing, and CI/CD."
        ),
    },
    {
        "title": "Applied AI / ML Engineer",
        "company": "Google",
        "location": "Bengaluru, India",
        "salary": "INR 28,00,000 - 42,00,000 / year",
        "source": "LinkedIn",
        "source_url": "https://www.linkedin.com/jobs/view/demo-ml-engineer-2",
        "description": (
            "Full-time Applied AI Engineer working on NLP, machine learning, and evaluation pipelines. "
            "Skills: Python, PyTorch, TensorFlow, NLP, scikit-learn, pandas, SQL, Docker, GCP. "
            "Hybrid role based in Bengaluru."
        ),
    },
    {
        "title": "Frontend React & TypeScript Engineer",
        "company": "Vercel",
        "location": "Remote",
        "salary": "$90,000 - $130,000 / year",
        "source": "Indeed",
        "source_url": "https://in.indeed.com/viewjob?jk=demo-frontend-react-3",
        "description": (
            "Join our remote team building fast developer interfaces. Full-time opportunity. "
            "Skills: TypeScript, React, Next.js, JavaScript, HTML, CSS, Tailwind, GraphQL, Git."
        ),
    },
    {
        "title": "Data Science Intern",
        "company": "Amazon",
        "location": "Hyderabad, India",
        "salary": "INR 65,000 / month",
        "source": "Naukri",
        "source_url": "https://www.naukri.com/job-listings-demo-ds-intern-4",
        "description": (
            "6-month Internship for students passionate about data science and machine learning. "
            "Skills: Python, SQL, pandas, numpy, scikit-learn, matplotlib, machine learning, AWS."
        ),
    },
    {
        "title": "DevOps & Cloud Platform Engineer",
        "company": "Microsoft",
        "location": "Pune, India",
        "salary": "INR 20,00,000 - 30,00,000 / year",
        "source": "Naukri",
        "source_url": "https://www.naukri.com/job-listings-demo-devops-5",
        "description": (
            "Full-time cloud platform role managing reliable deployments. "
            "Skills: AWS, Azure, Docker, Kubernetes, Terraform, CI/CD, Linux, Jenkins, Python, Git."
        ),
    },
    {
        "title": "Full-Stack Java & React Developer",
        "company": "Atlassian",
        "location": "Remote, India",
        "salary": "INR 18,00,000 - 28,00,000 / year",
        "source": "Indeed",
        "source_url": "https://in.indeed.com/viewjob?jk=demo-java-react-6",
        "description": (
            "Remote Full-time Full-Stack Engineer building collaboration software. "
            "Skills: Java, Spring, Springboot, React, TypeScript, PostgreSQL, Docker, REST API, Agile."
        ),
    },
    {
        "title": "Backend Engineer (Contract)",
        "company": "Razorpay",
        "location": "Remote, India",
        "salary": "INR 15,00,000 / year",
        "source": "Indeed",
        "source_url": "https://in.indeed.com/viewjob?jk=demo-contract-go-7",
        "description": (
            "Contract remote role building high-throughput checkout services. "
            "Skills: Go, PostgreSQL, Redis, Docker, Kubernetes, microservices, Linux, Git."
        ),
    },
    {
        "title": "Product Designer (UI/UX)",
        "company": "Linear",
        "location": "Remote",
        "salary": "$85,000 - $120,000 / year",
        "source": "LinkedIn",
        "source_url": "https://www.linkedin.com/jobs/view/demo-designer-8",
        "description": (
            "Full-time remote designer crafting crisp developer tools. "
            "Skills: Figma, HTML, CSS, prototyping, agile."
        ),
    },
]


def seed_database(
    db: Session,
    *,
    with_banners: bool = False,
    with_activity: bool = False,
) -> dict[str, int]:
    created_users = 0
    created_jobs = 0

    admin_email = os.getenv("SEED_ADMIN_EMAIL", "admin@jobai.local").strip().lower()
    admin_password = os.getenv("SEED_ADMIN_PASSWORD", "ChangeMeAdmin123!")

    if not db.query(User).filter(User.email == admin_email).first():
        db.add(
            User(
                name="JobAI Admin",
                email=admin_email,
                password=hash_password(admin_password),
                role="admin",
                skills="python, fastapi, sql, docker, aws",
            )
        )
        created_users += 1

    demo_email = "demo@jobai.local"
    demo_user = db.query(User).filter(User.email == demo_email).first()
    if not demo_user:
        demo_user = User(
            name="Demo Candidate",
            email=demo_email,
            password=hash_password("DemoUser123!"),
            role="user",
            skills="python, fastapi, sql, docker",
        )
        db.add(demo_user)
        created_users += 1

    db.flush()

    created_job_objects: list[Job] = []
    for raw in DEMO_JOBS:
        existing = db.query(Job).filter(Job.source_url == raw["source_url"]).first()
        if existing:
            if with_banners and not existing.image_url:
                try:
                    existing.image_url = generate_image(
                        existing.id, existing.title, existing.company, existing.category
                    )
                except Exception:
                    pass
            continue

        nlp_data = process_text(f"{raw['title']} {raw['description']}")
        skills_list = nlp_data["skills"] or ["general"]
        job = Job(
            title=raw["title"],
            company=raw["company"],
            location=raw["location"],
            salary=raw["salary"],
            source=raw["source"],
            source_url=raw["source_url"],
            description=raw["description"],
            clean_description=nlp_data["clean_text"],
            skills=", ".join(skills_list),
            summary=nlp_data["summary"],
            category=nlp_data["category"],
            job_type=nlp_data["job_type"],
            is_remote=nlp_data["is_remote"],
            status="completed",
            score=min(100, 40 + len(skills_list) * 6),
            is_duplicate=False,
        )
        db.add(job)
        db.flush()
        if with_banners:
            try:
                job.image_url = generate_image(
                    job.id, job.title, job.company, job.category
                )
            except Exception:
                pass
        db.add(JobAnalytics(job_id=job.id, source=job.source, status="success"))
        created_job_objects.append(job)
        created_jobs += 1

    # Seed realistic activity & saved jobs for demo user (CLI only so tests stay clean)
    if with_activity and demo_user and created_job_objects:
        if not db.query(UserSavedJob).filter(UserSavedJob.user_id == demo_user.id).first():
            for idx, action in [(0, "apply"), (0, "click"), (1, "click"), (2, "click")]:
                if idx < len(created_job_objects):
                    db.add(
                        UserActivity(
                            user_id=demo_user.id,
                            job_id=created_job_objects[idx].id,
                            action=action,
                        )
                    )
            for idx in (0, 1):
                if idx < len(created_job_objects):
                    j = created_job_objects[idx]
                    db.add(UserSavedJob(user_id=demo_user.id, job_id=j.id))
                    db.add(UserActivity(user_id=demo_user.id, job_id=j.id, action="save"))

    db.commit()
    return {"users_created": created_users, "jobs_created": created_jobs}


def main() -> None:
    db = SessionLocal()
    try:
        result = seed_database(db, with_banners=True, with_activity=True)
        print(f"Seed complete: {result}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
