#!/usr/bin/env bash
# Rehearses a release on a copy of the live site, on the server, without
# touching the live site. How and when to use it: docs/operations/releases.md.
#
#   bash deploy/rehearse.sh [--keep] [--use-latest] <branch> [<one-off command> [its options]]
#   bash deploy/rehearse.sh --serve    # open a copy kept with --keep (SSH tunnel to port 8001)
#   bash deploy/rehearse.sh --drop     # delete a copy kept with --keep
#
#   --keep        keep the copy afterwards, to look at it in a browser
#   --use-latest  use the newest backup instead of taking a new one
#
# It restores a backup into a scratch database and media folder, runs
# check_pages --save --editor-check on the deployed commit, then checks out
# <branch>, migrates, runs the one-off command (a manage.py command) and
# runs check_pages --compare --editor-check, where only new editor problems
# count. Reports and the log go to
# ~/rehearsal/reports/. Everything runs in ~/rehearsal/ with its own
# checkout, virtualenv and .env, against the database ifiplatform_rehearsal,
# so the live folder, database, media and cache are never changed.

set -euo pipefail

LIVE_DIR=/home/ubuntu/IfiPlatform
LIVE_ENV=$LIVE_DIR/ifiplatform/.env
BACKUPS=/mnt/backups
REHEARSAL_DIR=/home/ubuntu/rehearsal
CHECKOUT=$REHEARSAL_DIR/IfiPlatform
VENV=$REHEARSAL_DIR/venv
MEDIA_COPY=$REHEARSAL_DIR/media
SCRATCH_DB=ifiplatform_rehearsal   # check_pages --editor-check needs the _rehearsal ending
SERVE_PORT=8001
SELF=$(realpath "$0")

usage() {
    echo "Usage: bash deploy/rehearse.sh [--keep] [--use-latest] <branch> [<one-off command> [its options]]"
    echo "       bash deploy/rehearse.sh --serve | --drop"
    echo "See docs/operations/releases.md."
}

die() {
    echo "ERROR: $*" >&2
    exit 1
}

step() {
    echo
    echo "== $(date +%H:%M:%S)  $*"
}

# One value from the live .env, without surrounding quotes.
live_env() {
    sed -n "s/^$1=//p" "$LIVE_ENV" | tail -n 1 | sed -E "s/^(['\"])(.*)\1\$/\2/"
}

# From / so that postgres doesn't complain it can't read the current folder.
as_postgres() {
    (cd / && sudo -u postgres "$@")
}

copy_exists() {
    [ "$(as_postgres psql -XtAc "SELECT 1 FROM pg_database WHERE datname = '$SCRATCH_DB'")" = 1 ]
}

drop_copy() {
    as_postgres dropdb --if-exists --force "$SCRATCH_DB"
    rm -rf "$MEDIA_COPY" "$CHECKOUT/ifiplatform/django_cache"
}

# manage.py in the rehearsal checkout. env -i leaves out everything exported
# in this shell: a DB_NAME there would win over the rehearsal's .env.
# Unbuffered, so the log keeps output and errors in order.
CLEAN_ENV=(env -i HOME="$HOME" PATH="$VENV/bin:/usr/bin:/bin" LANG=C.UTF-8 PYTHONUNBUFFERED=1)
manage() {
    (cd "$CHECKOUT/ifiplatform" && "${CLEAN_ENV[@]}" "$VENV/bin/python" manage.py "$@")
}

# Stops unless Django in the rehearsal checkout would use the copy.
check_target() {
    local seen
    seen=$(manage shell --no-imports -c \
        "from django.conf import settings; print(settings.DATABASES['default']['NAME'], settings.MEDIA_ROOT)" \
        | tail -n 1)
    [ "$seen" = "$SCRATCH_DB $MEDIA_COPY" ] \
        || die "The rehearsal checkout would use '$seen' instead of the copy. Stopping."
}

write_env() {
    local hosts secret
    hosts=$(live_env DJANGO_ALLOWED_HOSTS)
    secret=$("$VENV/bin/python" -c 'import secrets; print(secrets.token_urlsafe(50))')
    (
        umask 077
        {
            echo "# Written by deploy/rehearse.sh for the rehearsal copy. Never the live site."
            echo "DEBUG=False"
            echo "USE_POSTGRES=True"
            echo "DJANGO_SECRET_KEY=$secret"
            echo "DJANGO_ALLOWED_HOSTS=${hosts:+$hosts,}localhost,127.0.0.1"
            echo "DB_NAME=$SCRATCH_DB"
            grep -E '^(DB_USER|DB_PASSWORD|DB_HOST|DB_PORT)=' "$LIVE_ENV"
            echo "MEDIA_ROOT=$MEDIA_COPY"
        } > "$CHECKOUT/ifiplatform/.env"
    )
}

# Checks out a commit and installs it: packages and static files.
use_commit() {
    git -C "$CHECKOUT" checkout --quiet --force --detach "$1"
    git -C "$CHECKOUT" clean --quiet -fd
    echo "At $(git -C "$CHECKOUT" log -1 --format='%h %s')"
    "$VENV/bin/pip" install --quiet --disable-pip-version-check -r "$CHECKOUT/requirements.txt"
    check_target
    manage collectstatic --noinput --clear -v 0
}

print_keep_help() {
    cat <<EOF

The copy is kept: database $SCRATCH_DB, media in $MEDIA_COPY.
To look at it in your browser:
  1. On the server:            bash $SELF --serve
  2. On your own computer:     ssh -N -L $SERVE_PORT:127.0.0.1:$SERVE_PORT <you>@<server>
     then open http://localhost:$SERVE_PORT/ and check that the address bar
     says localhost before you save anything.
It holds personal data. Delete it when you're done:
                               bash $SELF --drop
EOF
}

# --- Options ---

KEEP=false
USE_LATEST=false
MODE=rehearse
while [ $# -gt 0 ]; do
    case "$1" in
        --keep) KEEP=true ;;
        --use-latest) USE_LATEST=true ;;
        --serve) MODE=serve ;;
        --drop) MODE=drop ;;
        -h | --help) usage; exit 0 ;;
        -*) usage >&2; exit 2 ;;
        *) break ;;
    esac
    shift
done
if [ "$MODE" = rehearse ]; then
    [ $# -gt 0 ] || { usage >&2; exit 2; }
    BRANCH=$1
    shift
    ONE_OFF=("$@")
fi

# --- Guards ---

[ "$(id -u)" -ne 0 ] || die "Run this as ubuntu, not as root."
[ -r "$LIVE_ENV" ] || die "Can't read $LIVE_ENV."
LIVE_DB=$(live_env DB_NAME)
DB_USER=$(live_env DB_USER)
[ -n "$LIVE_DB" ] && [ -n "$DB_USER" ] || die "DB_NAME or DB_USER is missing in $LIVE_ENV."
[ "$LIVE_DB" != "$SCRATCH_DB" ] || die "The live database is called $SCRATCH_DB, the scratch name. Stopping."

mkdir -p "$REHEARSAL_DIR/reports"
chmod 700 "$REHEARSAL_DIR"
exec 9> "$REHEARSAL_DIR/.lock"
flock -n 9 || die "Another rehearse.sh is running (a rehearsal or --serve)."

if [ "$MODE" = drop ]; then
    drop_copy
    echo "Deleted the copy ($SCRATCH_DB and $MEDIA_COPY)."
    exit 0
fi

if [ "$MODE" = serve ]; then
    copy_exists && [ -d "$MEDIA_COPY" ] || die "There is no kept copy. Rehearse with --keep first."
    check_target
    echo "Serving the copy on 127.0.0.1:$SERVE_PORT. Ctrl+C stops it."
    cd "$CHECKOUT/ifiplatform"
    exec "${CLEAN_ENV[@]}" DEBUG=True "$VENV/bin/python" manage.py runserver "127.0.0.1:$SERVE_PORT"
fi

# --- The rehearsal ---

STARTED=$(date +%s)
OUT=$REHEARSAL_DIR/reports/$(date +%Y-%m-%d_%H%M)_${BRANCH//\//_}
mkdir -p "$OUT"
exec > >(tee -a "$OUT/rehearsal.log") 2>&1

COPY_MADE=false
RAN_TO_THE_END=false
finish() {
    local status=$?
    if [ "$COPY_MADE" = true ]; then
        if [ "$KEEP" = true ]; then
            print_keep_help
        else
            step "Deleting the copy"
            drop_copy || echo "WARNING: couldn't delete the copy. Run: bash $SELF --drop"
        fi
    fi
    [ "$RAN_TO_THE_END" = true ] || echo "The rehearsal stopped early because of the error above."
    echo "Reports and log: $OUT"
    echo "Took $(( ($(date +%s) - STARTED + 59) / 60 )) min."
    exit "$status"
}
trap finish EXIT
trap 'exit 130' INT TERM

echo "Rehearsing $BRANCH${ONE_OFF[*]:+, then manage.py ${ONE_OFF[*]}}"

step "1/8 The code: the deployed commit and $BRANCH"
[ -x "$VENV/bin/python" ] || "$LIVE_DIR/venv/bin/python" -m venv "$VENV"
if [ ! -d "$CHECKOUT/.git" ]; then
    git clone --quiet "$(git -C "$LIVE_DIR" remote get-url origin)" "$CHECKOUT"
fi
git -C "$CHECKOUT" fetch --quiet --prune origin
DEPLOYED=$(git -C "$LIVE_DIR" rev-parse HEAD)
git -C "$CHECKOUT" fetch --quiet "$LIVE_DIR" HEAD   # in case main has moved on since
git -C "$CHECKOUT" cat-file -e "$DEPLOYED:ifiplatform/apps/ifi_home_app/management/commands/check_pages.py" 2> /dev/null \
    || die "The deployed commit has no check_pages yet. Deploy it first."
TARGET=$(git -C "$CHECKOUT" rev-parse --verify --quiet "origin/$BRANCH^{commit}") \
    || die "There is no branch $BRANCH on GitHub."
git -C "$CHECKOUT" merge-base --is-ancestor origin/main "$TARGET" \
    || die "$BRANCH doesn't have everything on main. Merge main into it and push, so the rehearsal tests what will be merged."
echo "Deployed: $(git -C "$CHECKOUT" log -1 --format='%h %s' "$DEPLOYED")"
echo "$BRANCH: $(git -C "$CHECKOUT" log -1 --format='%h %s' "$TARGET")"

step "2/8 Disk space"
COPY_MADE=true
if copy_exists; then
    echo "Deleting the copy kept from an earlier rehearsal."
fi
drop_copy
db_bytes=$(as_postgres psql -XtAc "SELECT pg_database_size(current_database())" "$LIVE_DB")
media_bytes=$(du -sb "$LIVE_DIR/ifiplatform/media" | cut -f 1)
need=$((db_bytes + media_bytes + 1024 ** 3))
free=$(df -B1 --output=avail / | tail -n 1)
echo "The copy needs about $((need / 1024 ** 2)) MB; $((free / 1024 ** 2)) MB are free."
[ "$free" -gt "$need" ] || die "Not enough free disk space for the copy."

step "3/8 Backup"
if [ "$USE_LATEST" = true ]; then
    echo "Using the newest backup."
else
    bash "$LIVE_DIR/deploy/backup/backup_db.sh"
fi
DUMP=$(ls -t "$BACKUPS/postgres/${LIVE_DB}_"*.dump 2> /dev/null | head -n 1 || true)
[ -n "$DUMP" ] || die "No backup found in $BACKUPS/postgres."
STAMP=$(basename "$DUMP" .dump)
STAMP=${STAMP#"${LIVE_DB}_"}
MEDIA_ARCHIVE=$BACKUPS/media/media_$STAMP.tar.gz
[ -f "$MEDIA_ARCHIVE" ] || die "No media archive from the same backup as $DUMP."
echo "Using $DUMP and $MEDIA_ARCHIVE."

step "4/8 Restoring it into $SCRATCH_DB and $MEDIA_COPY"
as_postgres createdb -O "$DB_USER" "$SCRATCH_DB"
as_postgres pg_restore --no-owner --role="$DB_USER" -d "$SCRATCH_DB" < "$DUMP"
tar -xzf "$MEDIA_ARCHIVE" -C "$REHEARSAL_DIR"
[ -d "$MEDIA_COPY" ] || die "The media archive didn't unpack to $MEDIA_COPY."

step "5/8 The deployed commit"
write_env
use_commit "$DEPLOYED"

step "6/8 check_pages on the deployed commit, with the editor check"
manage check_pages --save "$OUT/before.json" --editor-check \
    || echo "(Problems on the deployed commit, listed above. They are on the live site already.)"
[ -f "$OUT/before.json" ] || die "check_pages didn't save its report."

step "7/8 $BRANCH: install, migrate${ONE_OFF[*]:+ and run ${ONE_OFF[*]}}"
use_commit "$TARGET"
manage migrate --noinput
if [ ${#ONE_OFF[@]} -gt 0 ]; then
    echo "manage.py ${ONE_OFF[*]}"
    manage "${ONE_OFF[@]}"
fi

step "8/8 check_pages: compared with the deployed commit, and the editor check"
if manage check_pages --compare "$OUT/before.json" --save "$OUT/after.json" --editor-check; then
    RAN_TO_THE_END=true
    echo
    echo "Rehearsal clean: no errors and no new problems in the editor."
    echo "Still read the changes above: are they the ones you expected?"
else
    RAN_TO_THE_END=true
    echo
    echo "check_pages found problems (above). Fix them and rehearse again."
    exit 1
fi
