"""Automated QA test execution, DeepEval, and report download endpoints."""

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.schemas import TestRunRequest, TestRunSummaryOut
from app.services.auth_service import AuthIdentity, require_admin
from app.services.deepeval_service import run_deepeval_evaluation
from app.services.test_runner_service import parse_latest_report, run_pytest_suite

router = APIRouter(prefix="/api/tests", tags=["Automated QA"])

SCENARIOS_PATH = (
    Path(__file__).resolve().parent.parent.parent / "tests" / "datasets" / "billing_test_scenarios.json"
)


@router.get("/results", response_model=TestRunSummaryOut)
def get_latest_test_results(_: AuthIdentity = Depends(require_admin)) -> TestRunSummaryOut:
    """Return the latest backend-generated Pytest execution report."""
    return parse_latest_report(record_history=False)


@router.post("/run", response_model=TestRunSummaryOut)
def execute_tests(
    payload: TestRunRequest,
    _: AuthIdentity = Depends(require_admin),
) -> TestRunSummaryOut:
    """Execute the Pytest QA suite (all tests or filtered by category)."""
    try:
        return run_pytest_suite(category=payload.category)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/report/download")
def download_test_report(
    format: str = Query(default="html", pattern="^(html|json)$"),
    _: AuthIdentity = Depends(require_admin),
) -> FileResponse:
    """Download the latest generated HTML or JSON test report."""
    reports = Path(get_settings().reports_dir)
    target = reports / ("latest_report.html" if format == "html" else "latest_report.json")
    if not target.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No test report has been generated yet. Run the test suite first.",
        )
    media_type = "text/html" if format == "html" else "application/json"
    return FileResponse(path=str(target), media_type=media_type, filename=target.name)


@router.get("/datasets")
def get_test_scenarios(_: AuthIdentity = Depends(require_admin)) -> list[dict]:
    """Return the 28 JSON test scenarios."""
    if not SCENARIOS_PATH.exists():
        return []
    return json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))


@router.get("/deepeval")
def get_deepeval_evaluation(
    _: AuthIdentity = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """Run or report status of DeepEval LLM evaluation (never fabricates scores)."""
    return run_deepeval_evaluation(db)
