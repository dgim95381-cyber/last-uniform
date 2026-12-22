#!/usr/bin/env bash
# 주간 갱신: GenRank.com API에서 새 측정 주 스냅샷을 받고 → 사이트를 다시 빌드 → 검사.
# 사용: GENRANK_API_KEY=... BASE_PATH=/last-uniform SITE_ORIGIN=https://<계정>.github.io/last-uniform ./scripts/weekly_refresh.sh
set -euo pipefail
cd "$(dirname "$0")/.."

: "${GENRANK_API_KEY:?GENRANK_API_KEY 환경변수가 필요합니다 (볼트의 GENRANK_API_KEY).}"
BASE="${BASE_PATH:-}"
ORIGIN="${SITE_ORIGIN:-https://last-uniform.example}"

echo "[1/4] GenRank.com API v2 스냅샷 받기 (끊기면 다시 실행하면 이어서 받습니다)"
python3 scripts/fetch_snapshot.py

echo "[2/4] 정적 사이트 빌드"
python3 scripts/build_site.py --base "$BASE" --origin "$ORIGIN"

echo "[3/4] 자체 검사"
python3 scripts/verify_site.py --base "$BASE"

echo "[4/4] 단위 테스트"
python3 -m unittest discover -s tests

echo "완료 — site/ 를 배포하세요 (GitHub Pages Actions면 워크플로가 이어서 처리)."
