"""Report serialization helpers."""
import json
from datetime import datetime, timezone
from pathlib import Path


def save_report(mode, target, results):
    reports_dir = Path("reports")
    reports_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    report_path = reports_dir / f"fuzr_{mode}_{timestamp}.json"
    anomalies = sum(1 for item in results if item.get("anomaly"))
    report = {
        "tool": "FUZR",
        "mode": mode,
        "target": str(target),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total_tests": len(results),
            "anomalies": anomalies,
        },
        "results": results,
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    report["report_path"] = str(report_path)
    return report
