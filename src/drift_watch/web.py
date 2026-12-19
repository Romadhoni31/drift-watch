from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from flask import Flask, Response, jsonify

from .collector import collect_status


def create_app(
    csv_drift_dir: Path,
    sql_profile_dir: Path,
    status_cache: Path | None = None,
) -> Flask:
    app = Flask(__name__)

    def _get_status() -> dict[str, Any]:
        if status_cache and status_cache.is_file():
            try:
                return json.loads(status_cache.read_text(encoding="utf-8"))
            except Exception:
                pass
        return collect_status(csv_drift_dir, sql_profile_dir)

    @app.get("/health")
    def health() -> Response:
        return jsonify({"ok": True, "service": "drift-watch"})

    @app.get("/status")
    def status_json() -> Response:
        payload = _get_status()
        code = 503 if payload.get("exit_code") == 2 else 200
        return jsonify(payload), code

    @app.get("/")
    def index() -> str:
        payload = _get_status()
        overall = payload.get("overall_status", "UNKNOWN")
        checked = payload.get("checked_at", "-")
        sources = payload.get("sources") or {}

        rows_html = []
        for name, info in sources.items():
            rows_html.append(
                f"<tr><td>{name}</td><td>{info.get('status')}</td>"
                f"<td>{info.get('exit_code')}</td><td>{info.get('present')}</td></tr>"
            )

        body = "\n".join(rows_html) if rows_html else "<tr><td colspan='4'>No sources</td></tr>"
        return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>drift-watch</title>
  <style>
    body {{ font-family: monospace; background: #111; color: #eee; margin: 2rem; }}
    table {{ border-collapse: collapse; width: 100%; max-width: 680px; margin-top: 1rem; }}
    th, td {{ border: 1px solid #333; padding: 0.5rem 0.75rem; text-align: left; }}
    .badge {{ padding: 0.2rem 0.5rem; border: 1px solid #666; }}
  </style>
</head>
<body>
  <h1>drift-watch</h1>
  <p>Overall: <span class="badge">{overall}</span> | Checked: {checked}</p>
  <table>
    <thead>
      <tr><th>Source</th><th>Status</th><th>Exit</th><th>Present</th></tr>
    </thead>
    <tbody>{body}</tbody>
  </table>
  <p><a href="/status" style="color:#7cf;">/status (JSON)</a></p>
</body>
</html>
"""

    return app
