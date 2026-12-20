#!/data/data/com.termux/files/usr/bin/bash
set -u

BASE="${HOME}/projects"
DW="${BASE}/drift-watch"
LOCK_DIR="${TMPDIR:-/data/data/com.termux/files/usr/tmp}/drift-watch-suite.lock"
LOG_FILE="${DW}/reports/cron.log"

mkdir -p "${DW}/reports"

if ! mkdir "${LOCK_DIR}" 2>/dev/null; then
  echo "$(date -Iseconds) SKIP: suite already running" >> "${LOG_FILE}"
  exit 0
fi
trap 'rmdir "${LOCK_DIR}" 2>/dev/null || true' EXIT

run_step() {
  local name="$1"
  shift
  echo "$(date -Iseconds) START ${name}" >> "${LOG_FILE}"
  "$@" >> "${LOG_FILE}" 2>&1
  local rc=$?
  echo "$(date -Iseconds) END ${name} rc=${rc}" >> "${LOG_FILE}"
}

# 1. sheet-lint (jika sample/target ada)
if [ -f "${BASE}/sheet-lint/data/sample.csv" ]; then
  run_step "sheet-lint" env PYTHONPATH="${BASE}/sheet-lint/src" python -m sheet_lint.cli lint \
    "${BASE}/sheet-lint/data/sample.csv" \
    --report-json "${BASE}/sheet-lint/reports/latest.json" \
    --report-md "${BASE}/sheet-lint/reports/latest.md"
fi

# 2. schema-check
if [ -f "${BASE}/schema-check/data/sample.csv" ] && [ -f "${BASE}/schema-check/config/schema.example.json" ]; then
  run_step "schema-check" env PYTHONPATH="${BASE}/schema-check/src" python -m schema_check.cli check \
    "${BASE}/schema-check/data/sample.csv" \
    --schema "${BASE}/schema-check/config/schema.example.json" \
    --report-json "${BASE}/schema-check/reports/latest.json" \
    --report-md "${BASE}/schema-check/reports/latest.md"
fi

# 3. reconcile-csv
if [ -f "${BASE}/reconcile-csv/data/a.csv" ] && [ -f "${BASE}/reconcile-csv/data/b.csv" ]; then
  run_step "reconcile-csv" env PYTHONPATH="${BASE}/reconcile-csv/src" python -m reconcile_csv.cli diff \
    "${BASE}/reconcile-csv/data/a.csv" "${BASE}/reconcile-csv/data/b.csv" \
    --keys id --cols qty --tol 0.05 \
    --report-json "${BASE}/reconcile-csv/reports/latest.json" \
    --report-md "${BASE}/reconcile-csv/reports/latest.md"
fi

# 4. Agregasi status + notifikasi opsional
PYTHONPATH="${DW}/src" python -m drift_watch.cli status \
  --config "${DW}/config/targets.toml" \
  --output "${DW}/reports/status.json" \
  --notify >> "${LOG_FILE}" 2>&1
exit $?
