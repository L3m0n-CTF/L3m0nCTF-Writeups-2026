#!/bin/sh
# Runs AFTER entrypoint.flag.sh, so INSTANCE_SEED and FLAG are already exported.
set -eu

: "${CHIRP_DATA:=/home/ctf/data}"
export CHIRP_DATA
mkdir -p "$CHIRP_DATA"

# Seed handles / posts / images / gate answers from this instance's seed.
cd /app
python seed.py

# The flag is passed through the environment only: it is never written to the
# database, a template, or the image filesystem.
exec gunicorn \
    --bind "0.0.0.0:${PORT:-80}" \
    --workers 1 --threads 8 --timeout 30 \
    --access-logfile - --error-logfile - \
    app:app
