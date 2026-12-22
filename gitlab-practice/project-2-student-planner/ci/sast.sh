set -euo pipefail
: "${SONAR_HOST_URL:?SONAR_HOST_URL is required}"
: "${SONAR_TOKEN:?SONAR_TOKEN is required}"
set +e
sonar-scanner
scan_status=$?
set -e
python3 ci/sonar_report.py | tee sast-summary.log
exit "$scan_status"
