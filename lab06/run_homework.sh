#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "${1:-}" == "zip" ]]; then
  zip -r homework_submission.zip homework \
    -x 'homework/outputs/*' 'homework/__pycache__/*' 'homework/**/__pycache__/*'
  echo "Created homework_submission.zip"
  exit 0
fi
uv run python -m homework.main "$@"