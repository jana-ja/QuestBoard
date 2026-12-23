#!/usr/bin/env bash
# Runs on the server: switches Quest Board to the given image tag.
# A rollback is the same command with the previous tag.
# GitHub Actions starts it over SSH with a key that can run nothing else, so the
# tag is untrusted input: validate it before doing anything.
#
#   sudo /opt/quest-board/infra/scripts/deploy.sh <tag>
set -euo pipefail

HEALTH_URL=${HEALTH_URL:-https://quest.217-154-117-3.sslip.io/api/health}

fail() { echo "Error: $*" >&2; exit 1; }

current_tag() { sed -n 's/^IMAGE_TAG=//p' .env; }

# Replaces only the IMAGE_TAG line. The new file is complete before it takes the
# place of the old one, and umask keeps it readable for root only (password!).
set_tag() {
  (umask 077 && sed "s/^IMAGE_TAG=.*/IMAGE_TAG=$1/" .env >.env.new) && mv .env.new .env
}

# Runs the migrations of the version from .env, while the previous one keeps serving.
# On a rollback the older image finds a newer database and leaves it alone.
migrate() { docker compose run --rm -T api python -m quest_board.migrate; }

# Starts the version from .env, waits for the healthchecks, then asks from
# outside through the edge proxy, the way a browser does.
start() {
  docker compose up -d --wait --wait-timeout 120 &&
    curl --fail --silent --show-error --output /dev/null --max-time 10 \
      --retry 5 --retry-delay 2 --retry-all-errors "$HEALTH_URL"
}

# The disk is small: keep only the running and the previous version.
remove_old_images() {
  docker image ls --format '{{.Repository}}:{{.Tag}}' |
    grep '/quest-board-\(api\|web\):' |
    grep -v -e ":$1\$" -e ":$2\$" |
    xargs -r docker image rm || true
}

main() {
  local tag=${1:-} previous previous_commit

  [[ $tag =~ ^[0-9a-f]{7,40}$ ]] || fail "usage: deploy.sh <tag>, the tag is a commit like 51e75db"
  cd "$(dirname "$0")/.."
  [ -w .env ] || fail "no access to infra/.env, run with sudo"
  previous=$(current_tag)
  [ -n "$previous" ] || fail "IMAGE_TAG is missing in infra/.env"

  # Download before touching anything: if this fails, the old version keeps running.
  echo "Pulling $tag (running: $previous)"
  IMAGE_TAG=$tag docker compose pull --quiet api caddy

  # Compose files and Caddyfile come from the repository, not from the images.
  previous_commit=$(git rev-parse HEAD)
  git pull --ff-only --quiet

  set_tag "$tag"
  echo "Migrating the database"
  if ! migrate; then
    # Nothing to restart: the previous containers were not touched.
    git reset --quiet --keep "$previous_commit"
    set_tag "$previous"
    fail "$tag was not deployed: the migration failed, $previous is still running"
  fi

  if start; then
    echo "Deployed $tag. Rollback: sudo $PWD/scripts/deploy.sh $previous"
    [ "$tag" = "$previous" ] || remove_old_images "$tag" "$previous"
    return
  fi

  docker compose logs --tail 30 api caddy >&2 || true
  [ "$tag" != "$previous" ] || fail "$tag does not get healthy, and there is no other version to return to"
  echo "$tag does not get healthy, going back to $previous" >&2
  git reset --quiet --keep "$previous_commit" # the config may be the culprit, too
  set_tag "$previous"
  start || fail "rollback to $previous failed too, check: sudo docker compose ps"
  fail "$tag was not deployed, $previous is running again"
}

# Bash reads scripts piece by piece, and "git pull" may replace this file while it
# runs. Inside a function everything is read first; "exit" stops reading after it.
main "$@"
exit
