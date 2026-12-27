#!/bin/bash
# kosu.sh REPO DIR LOG            the run: three workers, then birlestir          (DIR was made by `hazirla`)
# kosu.sh REPO DIR LOG DIR2       its repetition: yinele and two workers, then the comparison inside yinele
# Resumes with the same call. Prints exit codes and times only; the driver prints no value.
set -u
REPO=$1; DIR=$2; LOG=$3; NEW=${4:-}
PY="C:/Users/user/AppData/Local/Python/pythoncore-3.14-64/python.exe"
unset PYTHONPATH PYTHONIOENCODING GIT_OPTIONAL_LOCKS
export PYTHONDONTWRITEBYTECODE=1 TESARON_FROZEN="$REPO"
mkdir -p "$LOG"; cd "$REPO/v07" || exit 9
[ -z "$(find . -name __pycache__)" ] || { echo "byte code in the code folder"; exit 9; }
k() { nice -n 19 "$PY" -B araclar/kosu.py "$@"; }
if [ -z "$NEW" ]; then
  echo "run started $(date '+%F %T')"
  k parca --cikti "$DIR" --cift 0:334    > "$LOG/1a.txt" 2>&1 & A=$!
  k parca --cikti "$DIR" --cift 334:667  > "$LOG/1b.txt" 2>&1 & B=$!
  k parca --cikti "$DIR" --cift 667:1000 > "$LOG/1c.txt" 2>&1 & C=$!
  wait $A; a=$?; wait $B; b=$?; wait $C; c=$?
  echo "workers $a $b $c $(date '+%F %T')"; [ "$a$b$c" = 000 ] || exit 1
  k birlestir --cikti "$DIR" > "$LOG/1birlestir.txt" 2>&1; e=$?; echo "birlestir $e $(date '+%F %T')"; exit $e
else
  echo "repetition started $(date '+%F %T')"
  k yinele --cikti "$DIR" --yeni "$NEW" > "$LOG/2a.txt" 2>&1 & A=$!
  for i in $(seq 1 60); do [ -f "$NEW/PLAN.json" ] && break; sleep 1; done; sleep 3
  k parca --cikti "$NEW" --cift 334:667  > "$LOG/2b.txt" 2>&1 & B=$!
  k parca --cikti "$NEW" --cift 667:1000 > "$LOG/2c.txt" 2>&1 & C=$!
  wait $B; b=$?; wait $C; c=$?; wait $A; a=$?
  echo "yinele $a workers $b $c $(date '+%F %T')"; exit $a
fi
