#!/usr/bin/env bash
# Runs on the server: dumps the database, encrypts the dump and uploads it.
# Started every night by systemd/quest-board-backup.timer, by hand the same way:
#
#   sudo /opt/quest-board/infra/scripts/backup.sh
#
# The server can only encrypt (public key) and upload (write-only access key). It can
# neither read a backup nor remove one: the bucket deletes old ones itself (BACKUP.md).
set -euo pipefail

RCLONE_IMAGE=rclone/rclone:1.76.1

fail() { echo "Error: $*" >&2; exit 1; }

# Reads one value from .env without executing the file.
setting() { sed -n "s/^$1=//p" .env | tail -n 1; }

required() {
  local value
  value=$(setting "$1")
  [ -n "$value" ] || fail "$1 is missing in infra/.env"
  printf '%s' "$value"
}

# Only the names of the variables are on the command line: other users on the server
# can see the arguments of a process, but not its environment.
upload() {
  docker run --rm --interactive \
    --env RCLONE_S3_PROVIDER --env RCLONE_S3_ENDPOINT --env RCLONE_S3_REGION \
    --env RCLONE_S3_ACCESS_KEY_ID --env RCLONE_S3_SECRET_ACCESS_KEY \
    "$RCLONE_IMAGE" rcat --config "" --size "$(wc -c <"$1")" \
    --s3-no-check-bucket --s3-no-head ":s3:$bucket/$2" <"$1"
}

cd "$(dirname "$0")/.."
[ -r .env ] || fail "no access to infra/.env, run with sudo"
command -v age >/dev/null || fail "age is not installed"

recipient=$(required BACKUP_AGE_RECIPIENT)
bucket=$(required BACKUP_S3_BUCKET)
ping_url=$(required BACKUP_PING_URL)
RCLONE_S3_PROVIDER=Other
RCLONE_S3_ENDPOINT=$(required BACKUP_S3_ENDPOINT)
RCLONE_S3_REGION=$(printf '%s' "$RCLONE_S3_ENDPOINT" | cut -d. -f2) # s3.<region>.backblazeb2.com
RCLONE_S3_ACCESS_KEY_ID=$(required BACKUP_S3_KEY_ID)
RCLONE_S3_SECRET_ACCESS_KEY=$(required BACKUP_S3_SECRET)
export RCLONE_S3_PROVIDER RCLONE_S3_ENDPOINT RCLONE_S3_REGION
export RCLONE_S3_ACCESS_KEY_ID RCLONE_S3_SECRET_ACCESS_KEY

umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
name=quest-board-$(date -u +%Y-%m-%dT%H%M%SZ).dump.age

# Without the sessions: a restore must not bring back a session that was signed out.
# The variables are those of the container, hence the single quotes.
# shellcheck disable=SC2016
docker compose exec -T db sh -c \
  'exec pg_dump -U "$POSTGRES_USER" -Fc --exclude-table-data=sessions "$POSTGRES_DB"' >"$work/dump"

# An empty or truncated file must not count as a backup.
docker compose exec -T db pg_restore --list <"$work/dump" >"$work/contents"
grep -q 'TABLE DATA public users ' "$work/contents" || fail "the dump contains no users"

age --encrypt --recipient "$recipient" --output "$work/$name" "$work/dump"
upload "$work/$name" "$name"
echo "Uploaded $name ($(wc -c <"$work/$name") bytes)"

# Reports only success. If the report does not arrive, for whatever reason, the
# monitoring service sends a mail. The URL is secret, so it goes in through stdin.
printf 'url = "%s"\n' "$ping_url" |
  curl --config - --fail --silent --show-error --output /dev/null --max-time 10 --retry 5 ||
  echo "Warning: the backup is fine, but reporting it failed" >&2
