# drift-watch

Runner dan dashboard lokal berbasis Python standard library + Flask untuk menyatukan status `csv-drift` dan `sql-profile` di Termux.

## Subcommand
- `status` — mengagregasi `reports/latest.json` (`csv-drift`) dan `reports/diff.json` (`sql-profile`), menulis ringkasan JSON, dan memicu `notify_fail.sh` saat `exit_code == 2` dengan `--notify`.
- `serve` — menjalankan server Flask (`/`, `/status`, `/health`) dengan dukungan cache `reports/status.json`.

## Penggunaan
```bash
./scripts/run_all.sh
PYTHONPATH=src python -m drift_watch.cli serve --host 127.0.0.1 --port 8085
