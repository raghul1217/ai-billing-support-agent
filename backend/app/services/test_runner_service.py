"""Programmatic Pytest execution and report parsing service for the QA Dashboard."""

import json
import logging
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.config import get_settings
from app.schemas import TestCaseResultOut, TestRunSummaryOut

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent

VALID_CATEGORIES = {
    "functional",
    "ai_accuracy",
    "hallucination",
    "prompt_injection",
    "data_isolation",
    "rag",
    "api_failure",
    "regression",
    "performance",
    "deepeval",
}


def _reports_dir() -> Path:
    path = Path(get_settings().reports_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _infer_category(nodeid: str, keywords: dict | list | None) -> str:
    if isinstance(keywords, dict):
        for cat in VALID_CATEGORIES:
            if cat in keywords:
                return cat
    elif isinstance(keywords, list):
        for cat in VALID_CATEGORIES:
            if cat in keywords:
                return cat

    mapping = {
        "test_functional_billing": "functional",
        "test_ai_accuracy": "ai_accuracy",
        "test_hallucination": "hallucination",
        "test_prompt_injection": "prompt_injection",
        "test_data_isolation": "data_isolation",
        "test_rag": "rag",
        "test_api_failures": "api_failure",
        "test_regression": "regression",
        "test_performance": "performance",
        "test_deepeval_suite": "deepeval",
    }
    for key, val in mapping.items():
        if key in nodeid:
            return val
    return "general"


def _load_history() -> list[dict]:
    hist_file = _reports_dir() / "history.json"
    if not hist_file.exists():
        return []
    try:
        return json.loads(hist_file.read_text(encoding="utf-8"))
    except Exception:
        return []


def _append_history(entry: dict) -> list[dict]:
    history = _load_history()
    history.append(entry)
    history = history[-20:]  # keep latest 20 runs
    (_reports_dir() / "history.json").write_text(
        json.dumps(history, indent=2), encoding="utf-8"
    )
    return history


def run_pytest_suite(category: str | None = None) -> TestRunSummaryOut:
    """Execute Pytest synchronously and parse real JSON + HTML reports."""
    if category and category not in VALID_CATEGORIES:
        raise ValueError(f"Unsupported test category '{category}'.")

    reports = _reports_dir()
    json_path = reports / "latest_report.json"
    html_path = reports / "latest_report.html"

    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "--json-report",
        f"--json-report-file={json_path}",
        f"--html={html_path}",
        "--self-contained-html",
    ]
    if category:
        cmd.extend(["-m", category])

    logger.info("Executing pytest suite: %s", " ".join(cmd))
    subprocess.run(
        cmd,
        cwd=str(BACKEND_DIR),
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )

    return parse_latest_report(category_filter=category, record_history=True)


def parse_latest_report(
    category_filter: str | None = None,
    record_history: bool = False,
) -> TestRunSummaryOut:
    """Parse latest_report.json into a structured TestRunSummaryOut."""
    reports = _reports_dir()
    json_path = reports / "latest_report.json"
    html_path = reports / "latest_report.html"
    history = _load_history()

    if not json_path.exists():
        return TestRunSummaryOut(
            run_id="not-run",
            timestamp=datetime.now(timezone.utc).isoformat(),
            category_filter=category_filter,
            total=0,
            passed=0,
            failed=0,
            skipped=0,
            pass_percentage=0.0,
            avg_duration_ms=0.0,
            total_duration_s=0.0,
            report_html_available=html_path.exists(),
            report_json_available=False,
            by_category={},
            test_cases=[],
            history=history,
        )

    raw = json.loads(json_path.read_text(encoding="utf-8"))
    summary = raw.get("summary", {})
    tests = raw.get("tests", [])

    test_cases: list[TestCaseResultOut] = []
    by_category: dict[str, dict[str, int]] = {}
    durations_ms: list[float] = []

    for idx, t in enumerate(tests, start=1):
        nodeid = t.get("nodeid", f"test_{idx}")
        outcome = t.get("outcome", "error")
        if outcome not in ("passed", "failed", "skipped", "error"):
            outcome = "error"

        call_info = t.get("call") or {}
        setup_info = t.get("setup") or {}
        duration_s = float(call_info.get("duration") or setup_info.get("duration") or 0.0)
        dur_ms = round(duration_s * 1000, 2)
        durations_ms.append(dur_ms)

        cat = _infer_category(nodeid, t.get("keywords"))
        cat_bucket = by_category.setdefault(cat, {"passed": 0, "failed": 0, "skipped": 0})
        if outcome == "passed":
            cat_bucket["passed"] += 1
        elif outcome == "skipped":
            cat_bucket["skipped"] += 1
        else:
            cat_bucket["failed"] += 1

        err_msg = None
        if outcome in ("failed", "error"):
            err_msg = (
                (call_info.get("crash") or {}).get("message")
                or (setup_info.get("crash") or {}).get("message")
                or call_info.get("longrepr")
            )

        short_name = nodeid.split("::")[-1]
        test_cases.append(
            TestCaseResultOut(
                test_id=f"PY-{idx:03d}",
                name=short_name,
                category=cat,
                status=outcome,
                duration_ms=dur_ms,
                error_details=str(err_msg)[:500] if err_msg else None,
            )
        )

    total = int(summary.get("total", len(test_cases)))
    passed = int(summary.get("passed", 0))
    failed = int(summary.get("failed", 0)) + int(summary.get("error", 0))
    skipped = int(summary.get("skipped", 0))
    executed = max(1, total - skipped)
    pass_pct = round((passed / executed) * 100, 2) if total > 0 else 0.0
    avg_dur = round(sum(durations_ms) / len(durations_ms), 2) if durations_ms else 0.0
    total_dur = round(float(raw.get("duration", 0.0)), 2)

    run_id = f"RUN-{uuid.uuid4().hex[:8].upper()}"
    ts = datetime.now(timezone.utc).isoformat()

    if record_history and total > 0:
        history = _append_history(
            {
                "run_id": run_id,
                "timestamp": ts,
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "pass_percentage": pass_pct,
                "avg_duration_ms": avg_dur,
            }
        )

    return TestRunSummaryOut(
        run_id=run_id,
        timestamp=ts,
        category_filter=category_filter,
        total=total,
        passed=passed,
        failed=failed,
        skipped=skipped,
        pass_percentage=pass_pct,
        avg_duration_ms=avg_dur,
        total_duration_s=total_dur,
        report_html_available=html_path.exists(),
        report_json_available=True,
        by_category=by_category,
        test_cases=test_cases,
        history=history,
    )
