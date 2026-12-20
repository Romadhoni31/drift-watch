import json
import tempfile
import unittest
from pathlib import Path

from drift_watch.collector import collect_status


class DriftWatchCollectorTests(unittest.TestCase):
    def test_aggregates_six_sources_worst_exit(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            dirs = {}
            for name in [
                "csv-drift",
                "sql-profile",
                "tick-replay",
                "sheet-lint",
                "schema-check",
                "reconcile-csv",
            ]:
                d = root / name / "reports"
                d.mkdir(parents=True)
                dirs[name] = root / name

            (dirs["csv-drift"] / "reports" / "latest.json").write_text('{"status":"OK","exit_code":0}')
            (dirs["sql-profile"] / "reports" / "diff.json").write_text('{"status":"OK","exit_code":0}')
            (dirs["tick-replay"] / "reports" / "latest.json").write_text('{"status":"OK","exit_code":0}')
            (dirs["sheet-lint"] / "reports" / "latest.json").write_text('{"status":"OK","exit_code":0}')
            (dirs["schema-check"] / "reports" / "latest.json").write_text('{"status":"WARN","exit_code":1}')
            (dirs["reconcile-csv"] / "reports" / "latest.json").write_text('{"status":"FAIL","exit_code":2}')

            payload = collect_status(
                csv_drift_dir=dirs["csv-drift"],
                sql_profile_dir=dirs["sql-profile"],
                tick_replay_dir=dirs["tick-replay"],
                sheet_lint_dir=dirs["sheet-lint"],
                schema_check_dir=dirs["schema-check"],
                reconcile_csv_dir=dirs["reconcile-csv"],
            )
            self.assertEqual(payload["overall_status"], "FAIL")
            self.assertEqual(payload["exit_code"], 2)
            self.assertEqual(len(payload["sources"]), 6)
            self.assertEqual(payload["sources"]["schema-check"]["status"], "WARN")
            self.assertEqual(payload["sources"]["reconcile-csv"]["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
