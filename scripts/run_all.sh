#!/data/data/com.termux/files/usr/bin/sh
set -eu

DIR="/data/data/com.termux/files/home/projects/drift-watch"
cd "$DIR"
export PYTHONPATH="$DIR/src"

mkdir -p reports
set +e
python -m drift_watch.cli status \
  --config "$DIR/config/targets.toml" \
  --output "$DIR/reports/status.json" \
  --notify
CODE=$?
set -e
exit "$CODE"
