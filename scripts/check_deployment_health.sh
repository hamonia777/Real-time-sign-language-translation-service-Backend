#!/usr/bin/env bash
# 회사 화면과 실제 앱의 상태를 각각 확인한다.
set -euo pipefail
SERVICE_URL=${1:?Usage: check_deployment_health.sh SERVICE_URL}
FAILED=0
for URL in "$SERVICE_URL" "${SERVICE_URL}home.html" "${SERVICE_URL}openapi.json" "${SERVICE_URL}api/v1/users/ranking" "${SERVICE_URL}api/v1/learning/lessons?category=word"; do
  for i in $(seq 1 12); do
    CODE=$(curl --max-time 10 -s -o /dev/null -w "%{http_code}" "$URL" || true)
    [ "$CODE" = "200" ] && break
    sleep 5
  done
  echo "$URL -> $CODE"
  [ "$CODE" = "200" ] || FAILED=1
done
exit "$FAILED"
