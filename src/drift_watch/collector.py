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


def _source_entry(report: dict[str, Any] | None) -> dict[str, Any]:
    return {
        "present": report is not None,
        "status": (report or {}).get("status", "MISSING"),
        "exit_code": int((report or {}).get("exit_code", 0)),
    }


def collect_status(
    csv_drift_dir: Path,
    sql_profile_dir: Path,
    tick_replay_dir: Path | None = None,
    sheet_lint_dir: Path | None = None,
) -> dict[str, Any]:
    csv_report = _load_json(csv_drift_dir / "reports" / "latest.json")
    sql_report = _load_json(sql_profile_dir / "reports" / "diff.json")
    tick_report = (
        _load_json(tick_replay_dir / "reports" / "latest.json")
        if tick_replay_dir is not None
        else None
    )
    sheet_report = (
        _load_json(sheet_lint_dir / "reports" / "latest.json")
        if sheet_lint_dir is not None
        else None
    )

    sources = {
        "csv-drift": _source_entry(csv_report),
        "sql-profile": _source_entry(sql_report),
        "tick-replay": _source_entry(tick_report),
        "sheet-lint": _source_entry(sheet_report),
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
