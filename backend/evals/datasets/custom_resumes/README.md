# Custom Evaluation Resumes

Drop real `.pdf` or `.docx` resumes here to include them automatically when running:

```powershell
cd d:\Nexus\job-ai-search\backend
..\venv\Scripts\python.exe -m evals.generate_golden_dataset
```

Files are parsed locally via `app.services.resume.extractor.extract_resume_text()` (sanitized for prompt injections) and are excluded from Git by `.gitignore` so personal data is never committed.
