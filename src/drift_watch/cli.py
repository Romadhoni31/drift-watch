from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

from .collector import collect_status


def _load_config(cfg_path: Path) -> dict[str, str]:
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    paths = data.get("paths") or {}
    home = str(Path.home())
    return {
        "csv_drift_dir": paths.get("csv_drift_dir", f"{home}/projects/csv-drift"),
        "sql_profile_dir": paths.get("sql_profile_dir", f"{home}/projects/sql-profile"),
        "tick_replay_dir": paths.get("tick_replay_dir", f"{home}/projects/tick-replay"),
        "sheet_lint_dir": paths.get("sheet_lint_dir", f"{home}/projects/sheet-lint"),
        "schema_check_dir": paths.get("schema_check_dir", f"{home}/projects/schema-check"),
        "reconcile_csv_dir": paths.get("reconcile_csv_dir", f"{home}/projects/reconcile-csv"),
        "notify_script": paths.get("notify_script", ""),
    }


def cmd_status(args: argparse.Namespace) -> int:
    cfg = _load_config(Path(args.config))
    payload = collect_status(
        Path(cfg["csv_drift_dir"]),
        Path(cfg["sql_profile_dir"]),
        Path(cfg["tick_replay_dir"]),
        Path(cfg["sheet_lint_dir"]),
        Path(cfg["schema_check_dir"]),
        Path(cfg["reconcile_csv_dir"]),
    )

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(payload, indent=2))
    if payload["exit_code"] == 2 and args.notify and cfg["notify_script"]:
        ns = Path(cfg["notify_script"])
        if ns.is_file() and os.access(ns, os.X_OK):
            subprocess.run([str(ns)], check=False)
    return payload["exit_code"]


def cmd_serve(args: argparse.Namespace) -> int:
    try:
        from .web import create_app
    except ImportError as exc:
        print(f"Flask belum terpasang di env ini: {exc}", file=sys.stderr)
        return 3

    cfg = _load_config(Path(args.config))
    cache_path = Path(args.cache) if args.cache else None
    app = create_app(
        csv_drift_dir=Path(cfg["csv_drift_dir"]),
        sql_profile_dir=Path(cfg["sql_profile_dir"]),
        tick_replay_dir=Path(cfg["tick_replay_dir"]),
        sheet_lint_dir=Path(cfg["sheet_lint_dir"]),
        schema_check_dir=Path(cfg["schema_check_dir"]),
        reconcile_csv_dir=Path(cfg["reconcile_csv_dir"]),
        status_cache=cache_path,
    )
    app.run(host=args.host, port=args.port, debug=False)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="drift-watch")
    sub = p.add_subparsers(dest="command", required=True)

    st = sub.add_parser("status", help="Agregasi status seluruh tool di suite")
    st.add_argument("--config", default="config/targets.toml")
    st.add_argument("--output", help="Simpan ringkasan JSON")
    st.add_argument("--notify", action="store_true")
    st.set_defaults(func=cmd_status)

    sv = sub.add_parser("serve", help="Jalankan dashboard Flask (/ & /status)")
    sv.add_argument("--config", default="config/targets.toml")
    sv.add_argument("--cache", default="reports/status.json")
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--port", type=int, default=8085)
    sv.set_defaults(func=cmd_serve)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
