#!/usr/bin/env bash
# 앱을 실행하지 않고 배포 이미지에서 회사 소개에 필요한 정적 파일만 꺼낸다.
set -euo pipefail

IMAGE=${1:?Usage: export_company_site.sh IMAGE [DESTINATION]}
DESTINATION=${2:-company-site}
ASSET_CONTAINER=$(docker create "$IMAGE")
trap 'docker rm "$ASSET_CONTAINER" >/dev/null' EXIT

mkdir -p "$DESTINATION/releases"
RELEASE_DIR=$(mktemp -d "$DESTINATION/releases/release.XXXXXX")
mkdir -p "$RELEASE_DIR/html" "$RELEASE_DIR/css" "$RELEASE_DIR/js" "$RELEASE_DIR/images"
for asset in html/company.html css/company.css js/company.js logo.png images/hand_icon.png; do
  docker cp "$ASSET_CONTAINER:/app/frontend/$asset" "$RELEASE_DIR/$asset"
  test -s "$RELEASE_DIR/$asset"
done
chmod 755 "$RELEASE_DIR"
RELEASE_LINK="$DESTINATION/.current-$ASSET_CONTAINER"
ln -s "releases/$(basename "$RELEASE_DIR")" "$RELEASE_LINK"
python3 - "$RELEASE_LINK" "$DESTINATION/current" <<'PY'
import os
import sys
os.replace(sys.argv[1], sys.argv[2])
PY
echo "Company introduction assets exported."
