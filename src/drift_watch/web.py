from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .collector import collect_status

try:
    from flask import Flask, jsonify, render_template_string
except ImportError:  # pragma: no cover
    Flask = None  # type: ignore[assignment]


_HTML = """<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>drift-watch</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 1.5rem; background: #0f172a; color: #e2e8f0; }
    .badge { display: inline-block; padding: 0.2rem 0.6rem; border-radius: 6px; font-weight: 700; }
    .OK { background: #14532d; color: #86efac; }
    .WARN { background: #713f12; color: #fde047; }
    .FAIL { background: #7f1d1d; color: #fca5a5; }
    .MISSING { background: #334155; color: #cbd5e1; }
    table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
    th, td { text-align: left; padding: 0.6rem; border-bottom: 1px solid #1e293b; }
    code { color: #93c5fd; }
  </style>
</head>
<body>
  <h1>drift-watch</h1>
  <p>Overall: <span class="badge {{ data.overall_status }}">{{ data.overall_status }}</span> (exit={{ data.exit_code }})</p>
  <p>Checked at: <code>{{ data.checked_at }}</code></p>
  <table>
    <thead>
      <tr><th>Source</th><th>Status</th><th>Exit</th><th>Present</th></tr>
    </thead>
    <tbody>
      {% for name, info in data.sources.items() %}
      <tr>
        <td><code>{{ name }}</code></td>
        <td><span class="badge {{ info.status }}">{{ info.status }}</span></td>
        <td>{{ info.exit_code }}</td>
        <td>{{ "yes" if info.present else "no" }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</body>
</html>
"""


def _read_cached_or_collect(
    csv_drift_dir: Path,
    sql_profile_dir: Path,
    tick_replay_dir: Path | None = None,
    sheet_lint_dir: Path | None = None,
    schema_check_dir: Path | None = None,
    reconcile_csv_dir: Path | None = None,
    status_cache: Path | None = None,
) -> dict[str, Any]:
    if status_cache and status_cache.is_file():
        try:
            cached = json.loads(status_cache.read_text(encoding="utf-8"))
            if isinstance(cached, dict) and "sources" in cached:
                return cached
        except Exception:
            pass

    return collect_status(
        csv_drift_dir=csv_drift_dir,
        sql_profile_dir=sql_profile_dir,
        tick_replay_dir=tick_replay_dir,
        sheet_lint_dir=sheet_lint_dir,
        schema_check_dir=schema_check_dir,
        reconcile_csv_dir=reconcile_csv_dir,
    )


def create_app(
    csv_drift_dir: Path,
    sql_profile_dir: Path,
    tick_replay_dir: Path | None = None,
    sheet_lint_dir: Path | None = None,
    schema_check_dir: Path | None = None,
    reconcile_csv_dir: Path | None = None,
    status_cache: Path | None = None,
):
    if Flask is None:
        raise RuntimeError("Flask tidak tersedia")

    app = Flask(__name__)

    def _payload() -> dict[str, Any]:
        return _read_cached_or_collect(
            csv_drift_dir=csv_drift_dir,
            sql_profile_dir=sql_profile_dir,
            tick_replay_dir=tick_replay_dir,
            sheet_lint_dir=sheet_lint_dir,
            schema_check_dir=schema_check_dir,
            reconcile_csv_dir=reconcile_csv_dir,
            status_cache=status_cache,
        )

    @app.get("/")
    def index():
        return render_template_string(_HTML, data=_payload())

    @app.get("/status")
    def status_json():
        payload = _payload()
        return jsonify(payload), (500 if payload.get("exit_code") == 2 else 200)

    return app
