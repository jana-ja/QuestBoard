#!/usr/bin/env bash
# Runs in GitHub Actions after a merge, or by hand on the Mac: builds both images for the server and pushes them to the
# registry. The tag is the current commit. Changes nothing on the server.
set -euo pipefail

cd "$(dirname "$0")/../.."

fail() { echo "Error: $*" >&2; exit 1; }

# The tag promises "this image is exactly this commit on main".
[ -z "$(git status --porcelain)" ] || fail "uncommitted changes, commit or stash them first"
git fetch --quiet origin main
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ] ||
  fail "not on the latest main, run: git switch main && git pull"

TAG=$(git rev-parse --short HEAD)
REGISTRY=${REGISTRY:-ghcr.io/jana-ja}

# Build both first, push afterwards: a failing build leaves nothing half released.
# linux/amd64: the Mac has an ARM processor, the server an x86 one.
docker buildx build --platform linux/amd64 --load -t "$REGISTRY/quest-board-api:$TAG" backend
docker buildx build --platform linux/amd64 --load -t "$REGISTRY/quest-board-web:$TAG" frontend
docker push "$REGISTRY/quest-board-api:$TAG"
docker push "$REGISTRY/quest-board-web:$TAG"

echo
echo "Released $TAG. Now on the server:"
echo "sudo /opt/quest-board/infra/scripts/deploy.sh $TAG"
