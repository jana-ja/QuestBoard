#!/usr/bin/env bash
# Restores a backup, on the server or on the Mac:
#
#   infra/scripts/restore.sh <file.dump.age>
#
# The backup goes into a new database first. Only after a confirmation the two are
# swapped, and the previous database stays under another name.
set -euo pipefail

fail() { echo "Error: $*" >&2; exit 1; }

in_db() { docker compose exec -T db "$@"; }
sql() { in_db psql --no-psqlrc --quiet --tuples-only --no-align --set=ON_ERROR_STOP=1 -U "$user" -d postgres "$@"; }

# Shows what somebody can recognise: how much is in there and how recent it is.
summary() {
  in_db psql --no-psqlrc --set=ON_ERROR_STOP=1 -U "$user" -d "$1" -c \
    "SELECT (SELECT count(*) FROM users) AS users,
            (SELECT count(*) FROM quests) AS quests,
            (SELECT count(*) FROM quest_instances) AS instances,
            (SELECT max(created_at) FROM quests) AS newest_quest"
}

cleanup() {
  local status=$?
  rm -rf "$work"
  [ -z "$unfinished" ] || in_db dropdb -U "$user" --if-exists "$unfinished" </dev/null || true
  [ -z "$stopped" ] || docker compose start api caddy || true
  # Last, so that it does not get lost between the messages of Compose.
  if [ -n "$unfinished" ]; then
    echo "Not restored, the current database is unchanged. The reason is further up." >&2
  elif [ -n "$stopped" ]; then
    echo "The backup is in place, but a later step failed. Previous database: $old" >&2
  fi
  exit "$status"
}

[ $# -eq 1 ] || fail "usage: restore.sh <file.dump.age>"
[ -r "$1" ] || fail "cannot read $1"
command -v age >/dev/null || fail "age is not installed"
file=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
cd "$(dirname "$0")/.."
[ -r .env ] || fail "no access to infra/.env, run with sudo"

umask 077
work=$(mktemp -d)
unfinished=
stopped=
trap cleanup EXIT

# The key is only typed in, never stored: it belongs in the password manager.
printf 'Private key (AGE-SECRET-KEY-…, input stays hidden): ' >&2
read -rs key
echo >&2
printf '%s\n' "$key" | age --decrypt --identity - --output "$work/dump" "$file" ||
  fail "cannot decrypt: wrong key or damaged file"
unset key

# The dump refers to the database users, so they have to exist first.
docker compose up -d --wait db
docker compose run --rm -T db-roles </dev/null
user=$(in_db printenv POSTGRES_USER </dev/null)
db=$(in_db printenv POSTGRES_DB </dev/null)
stamp=$(date -u +%Y%m%d_%H%M%S)
new=${db}_restore_$stamp
old=${db}_before_$stamp

unfinished=$new
in_db createdb -U "$user" "$new" </dev/null
in_db pg_restore -U "$user" --exit-on-error --single-transaction -d "$new" <"$work/dump"

echo "In the backup:"
summary "$new" </dev/null
echo "In the current database:"
summary "$db" </dev/null 2>/dev/null || echo "(no quests in there yet)"

printf 'Replace the current database? It is kept as %s. Type "restore": ' "$old" >&2
read -r answer
[ "$answer" = restore ] || fail "stopped"

# Both names change together or not at all. PostgreSQL refuses while somebody is
# connected, for example a second backend or a database tool.
stopped=yes
docker compose stop api caddy
sql --single-transaction \
  -c "ALTER DATABASE \"$db\" RENAME TO \"$old\"" \
  -c "ALTER DATABASE \"$new\" RENAME TO \"$db\"" </dev/null
unfinished=

# An older backup may lack the newest migrations. Rights of the database itself are not
# in the dump, db-roles sets them again.
docker compose run --rm -T db-roles </dev/null
docker compose run --rm -T migrate </dev/null
docker compose up -d --wait
stopped=

echo "Restored. Everybody has to sign in again."
echo "The previous database is still there. Once everything is fine, delete it:"
echo "  docker compose exec db dropdb -U $user $old"
