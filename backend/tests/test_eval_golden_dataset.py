import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from evals.generate_golden_dataset import OUTPUT_PATH, build_golden_dataset, save_golden_dataset
from evals.schemas import GoldenDataset, GoldenJob, GoldenResume


def test_generated_golden_dataset_validates_schema():
    ds = save_golden_dataset(OUTPUT_PATH, include_custom=False)
    assert OUTPUT_PATH.exists()

    reloaded = GoldenDataset.model_validate(json.loads(OUTPUT_PATH.read_text(encoding="utf-8")))
    assert reloaded.version == ds.version
    assert len(reloaded.resumes) == 3
    assert len(reloaded.jobs) == 15
    assert len(reloaded.injection_cases) == 3


def test_golden_dataset_rejects_broken_job_references():
    with pytest.raises(ValidationError, match="unknown job IDs"):
        GoldenDataset(
            generated_at="2026-12-26T00:00:00Z",
            resumes=[
                GoldenResume(
                    id="r1",
                    label="Test Resume",
                    raw_text="Python developer with FastAPI, SQL, and Docker experience building APIs.",
                    expected_job_ids=["non_existent_job"],
                )
            ],
            jobs=[
                GoldenJob(
                    id=f"j{i}",
                    title=f"Job {i}",
                    company="Acme",
                    category="Software Engineering",
                    description="Python backend engineering role building scalable APIs and services.",
                )
                for i in range(5)
            ],
        )


def test_golden_dataset_rejects_expected_distractor_overlap():
    with pytest.raises(ValidationError, match="overlapping expected & distractor"):
        GoldenDataset(
            generated_at="2026-12-26T00:00:00Z",
            resumes=[
                GoldenResume(
                    id="r1",
                    label="Overlap Resume",
                    raw_text="Python developer with FastAPI, SQL, and Docker experience building APIs.",
                    expected_job_ids=["j0"],
                    distractor_job_ids=["j0"],
                )
            ],
            jobs=[
                GoldenJob(
                    id=f"j{i}",
                    title=f"Job {i}",
                    company="Acme",
                    category="Software Engineering",
                    description="Python backend engineering role building scalable APIs and services.",
                )
                for i in range(5)
            ],
        )


def test_custom_resume_folder_is_handled_gracefully(tmp_path: Path):
    ds = build_golden_dataset(include_custom=True)
    assert len(ds.resumes) >= 3
