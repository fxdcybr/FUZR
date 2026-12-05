import json
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = PROJECT_ROOT / "reports"
CRASHES_DIR = PROJECT_ROOT / "crashes"


def save_report(mode, target, results):
    """Save a JSON report and preserve inputs that caused anomalies."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    CRASHES_DIR.mkdir(parents=True, exist_ok=True)

    counts = {
        "total": len(results),
        "passed": sum(item["status"] == "ok" for item in results),
        "crashes": sum(item["status"] == "crash" for item in results),
        "timeouts": sum(item["status"] == "timeout" for item in results),
        "server_errors": sum(item["status"] == "server_error" for item in results),
        "other_errors": sum(
            item["status"] in {"nonzero_exit", "request_error"}
            for item in results
        ),
    }

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    report_path = REPORTS_DIR / f"fuzr_{mode}_{timestamp}.json"

    for index, item in enumerate(results, start=1):
        if item["status"] in {"crash", "timeout", "server_error"}:
            crash_path = CRASHES_DIR / f"{mode}_{timestamp}_{index}.txt"
            crash_path.write_text(item.get("input", ""), encoding="utf-8")

    report = {
        "tool": "FUZR",
        "mode": mode,
        "target": str(target),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "summary": counts,
        "results": results,
    }

    report_path.write_text(
        json.dumps(report, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    return report_path, counts