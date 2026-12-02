#!/usr/bin/env bash
# Build dist/ and publish it to the gh-pages branch (GitHub Pages, branch source).
#
#   ./scripts/deploy-pages.sh                                 # deploy to the live Pages URL
#   SITE_URL=https://example.com ./scripts/deploy-pages.sh    # deploy against another base URL
#
# The build validates the site first: a broken internal link, an orphan page or
# invalid JSON-LD stops the deploy before anything is pushed.
set -euo pipefail

cd "$(dirname "$0")/.."
BASE_URL="${SITE_URL:-https://khk1211-ai.github.io/solostack-directory}"
REMOTE="${REMOTE:-https://github.com/khk1211-ai/solostack-directory.git}"

python3 build.py --base-url "$BASE_URL"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cp -a dist/. "$tmp"/
git -C "$tmp" init -q -b gh-pages
git -C "$tmp" add -A -f
git -C "$tmp" -c user.name="SoloStack deploy" -c user.email="publicbox@naver.com" \
  -c commit.gpgsign=false commit -q -m "Deploy $(date -u +%Y-%m-%dT%H:%M:%SZ) from build.py"
git -C "$tmp" push --quiet --force "$REMOTE" gh-pages
echo "Published to $REMOTE (gh-pages, base $BASE_URL)"
