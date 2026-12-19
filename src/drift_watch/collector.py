from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"status": "WARN", "error": f"unreadable JSON: {path}"}


def collect_status(csv_drift_dir: Path, sql_profile_dir: Path) -> dict[str, Any]:
    csv_report = _load_json(csv_drift_dir / "reports" / "latest.json")
    sql_report = _load_json(sql_profile_dir / "reports" / "diff.json")

    sources = {
        "csv-drift": {
            "present": csv_report is not None,
            "status": (csv_report or {}).get("status", "MISSING"),
            "exit_code": int((csv_report or {}).get("exit_code", 0)),
        },
        "sql-profile": {
            "present": sql_report is not None,
            "status": (sql_report or {}).get("status", "MISSING"),
            "exit_code": int((sql_report or {}).get("exit_code", 0)),
        },
    }

    codes = [s["exit_code"] for s in sources.values()]
    if 2 in codes:
        overall_code, overall_status = 2, "FAIL"
    elif 1 in codes:
        overall_code, overall_status = 1, "WARN"
    else:
        overall_code, overall_status = 0, "OK"

    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "overall_status": overall_status,
        "exit_code": overall_code,
        "sources": sources,
    }
