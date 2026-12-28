#!/bin/bash
# kosu.sh REPO DIR LOG WORKERS          the run: `part` in WORKERS processes, then `merge`   (DIR was made by `prepare`)
# kosu.sh REPO DIR LOG WORKERS DIR2     its repetition: `repeat --prepare-only`, the parts in DIR2, then `repeat`, which compares
# Resumes with the same call. Prints times, numbers of finished records and exit codes only; the output of the driver goes to
# LOG/run or LOG/repeat, one file for every range.
# Exit status: 0 done; 9 this script refuses, nothing was started; 11 the repetition differs; 12 refused, 13 stopped,
# 14 interrupted (the codes 2, 3, 4 of the driver); 15 records are missing, `merge` / `repeat` was not called; 19 another end.
set -u
TOTAL=1000 HEAD=50 HEAD_STEP=4 STEP=10      # the first HEAD pairs are slow: they are handed out first, in small ranges

refuse() { echo "refused: $1" >&2; exit 9; }
now() { date '+%F %T'; }
abs() { case "$1" in /*|[A-Za-z]:*) printf '%s' "$1";; *) printf '%s' "$PWD/$1";; esac; }

[ $# -eq 4 ] || [ $# -eq 5 ] || refuse "the call is kosu.sh REPO DIR LOG WORKERS [DIR2]"
for a in "$@"; do [ -n "$a" ] || refuse "an argument is empty"; done
REPO=$(abs "$1"); DIR=$(abs "$2"); LOG=$(abs "$3"); WORKERS=$4; NEW=
[ $# -eq 4 ] || NEW=$(abs "$5")
[[ $WORKERS =~ ^[1-9][0-9]*$ ]] || refuse "WORKERS is not a positive number"
[ -f "$REPO/v08/run_study.py" ] && [ -d "$REPO/v07" ] || refuse "REPO holds no v08/run_study.py and v07"
[ -z "$(find "$REPO/v08" "$REPO/v07" \( -name __pycache__ -o -name '*.pyc' \) -print)" ] || refuse "byte code in the code folders"
[ -f "$DIR/PLAN.json" ] || refuse "DIR is not a prepared folder"

PY="C:/Users/user/AppData/Local/Python/pythoncore-3.14-64/python.exe"
unset PYTHONPATH PYTHONIOENCODING GIT_OPTIONAL_LOCKS
export PYTHONDONTWRITEBYTECODE=1 TESARON_FROZEN="$REPO"
if [ -z "$NEW" ]; then OUT=$DIR; LOGS=$LOG/run; WHAT=run; else OUT=$NEW; LOGS=$LOG/repeat; WHAT=repetition; fi
mkdir -p "$LOGS" || refuse "LOG cannot be made"
cd "$REPO/v08" || refuse "REPO/v08 cannot be entered"

driver() { nice -n 19 "$PY" -B run_study.py "$@"; }
count() { find "$OUT/kayit" -maxdepth 1 -name 'cift_[0-9][0-9][0-9][0-9].json' 2>/dev/null | wc -l | tr -d ' '; }
own_code() { case $1 in 2) echo 12;; 3) echo 13;; 4) echo 14;; *) echo 19;; esac; }
listing() { echo "LISTING.json sha256 $(sha256sum < "$1/LISTING.json" | cut -d' ' -f1)"; }

echo "$WHAT started $(now)"

if [ -n "$NEW" ]; then
    # A repetition that is whole: RESULT.json is written only after the comparison, LISTING.json after it. The driver refuses
    # such a folder, so the script says itself that nothing is left to do.
    if [ -f "$NEW/LISTING.json" ] && [ -f "$NEW/REPETITION.json" ] && [ ! -e "$NEW/DURDU.json" ] \
            && cmp -s "$DIR/PLAN.json" "$NEW/PLAN.json" && cmp -s "$DIR/RESULT.json" "$NEW/RESULT.json" \
            && cmp -s "$DIR/REPORT.txt" "$NEW/REPORT.txt"; then
        echo "the repetition is complete already, records $(count) of $TOTAL"
        listing "$NEW"; exit 0
    fi
    driver repeat --out "$DIR" --new "$NEW" --prepare-only >> "$LOGS/prepare.txt" 2>&1; e=$?
    echo "prepare-only exit $e $(now)"
    [ $e -eq 0 ] || exit "$(own_code $e)"
fi

# ---- the ranges: WORKERS processes, each takes the next range as soon as it is free
ranges() {
    local a=0 b
    while [ $a -lt $TOTAL ]; do
        if [ $a -lt $HEAD ]; then b=$((a + HEAD_STEP)); [ $b -le $HEAD ] || b=$HEAD; else b=$((a + STEP)); fi
        [ $b -le $TOTAL ] || b=$TOTAL
        echo "$a:$b"; a=$b
    done
}
one_range() {
    local range=$1 file code
    [ -z "$(ls -A "$HALT")" ] || return 0      # a range has failed: no new one is started
    file=$(printf 'part_%04d_%04d' "${range%:*}" "${range#*:}")
    driver part --out "$OUT" --pairs "$range" >> "$LOGS/$file.txt" 2>&1; code=$?
    [ $code -eq 0 ] || echo "$range $code" > "$HALT/$file"
    echo "range $range exit $code, records $(count) of $TOTAL, $(now)"
}
HALT=$(mktemp -d "$LOGS/halt.XXXXXX") || refuse "LOG cannot be written"
export -f driver count now one_range
export PY OUT LOGS HALT TOTAL
echo "records $(count) of $TOTAL"
ranges | xargs -n 1 -P "$WORKERS" bash -c 'one_range "$1"' _; x=$?

codes=
for f in "$HALT"/*; do
    [ -f "$f" ] || continue
    read -r range code < "$f"
    echo "failed: range $range exit $code"
    codes="$codes $code"
done
if [ -n "$codes" ]; then          # stopped before refused before another end before interrupted
    for c in $codes; do [ "$c" != 3 ] || exit 13; done
    for c in $codes; do [ "$c" != 2 ] || exit 12; done
    for c in $codes; do [ "$c" = 4 ] || exit 19; done
    exit 14
fi
rmdir "$HALT"
[ $x -eq 0 ] || { echo "xargs exit $x"; exit 19; }
n=$(count)
[ "$n" -eq $TOTAL ] || { echo "records $n of $TOTAL: the last step is not called"; exit 15; }

# ---- the last step
if [ -z "$NEW" ]; then
    driver merge --out "$DIR" >> "$LOGS/merge.txt" 2>&1; e=$?
    echo "merge exit $e, records $n of $TOTAL, $(now)"
    [ $e -eq 0 ] || exit "$(own_code $e)"
else
    driver repeat --out "$DIR" --new "$NEW" >> "$LOGS/compare.txt" 2>&1; e=$?
    echo "repeat exit $e, records $n of $TOTAL, $(now)"
    [ $e -ne 1 ] || exit 11
    [ $e -eq 0 ] || exit "$(own_code $e)"
fi
listing "$OUT"
