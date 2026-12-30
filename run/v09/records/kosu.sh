#!/bin/bash
# kosu.sh REPO DIR LOG WORKERS          the run: `part` in WORKERS processes, then `merge`   (DIR was made by `prepare`)
# kosu.sh REPO DIR LOG WORKERS DIR2     its repetition: `repeat --prepare-only`, the parts in DIR2, then `repeat`, which compares
# Resumes with the same call. Prints times, numbers of finished records and exit codes only; the output of the driver goes to
# LOG/run or LOG/repeat, one file for every range.
# Exit status: 0 done; 9 this script refuses, nothing was started; 11 the repetition differs; 12 refused, 13 stopped,
# 14 interrupted (the codes 2, 3, 4 of the driver); 15 records are missing, `merge` / `repeat` was not called; 19 another end.
# Every pair starts a learning process (`-m course.learn_process`) beside its worker, which waits for it. A worker that is killed alone leaves that child
# behind: it learns to the end, fails to write into the closed pipe and ends; it writes no file. A killed script may leave workers too. Both are looked for
# at the start: the script refuses while a worker of DIR or DIR2, or a learning process without its worker, is still running.
set -u
TOTAL=1000 STEP=5      # every pair takes about 50 s, some up to 170 s: small ranges, all alike

refuse() { echo "refused: $1" >&2; exit 9; }
now() { date '+%F %T'; }
abs() { case "$1" in /*|[A-Za-z]:*) printf '%s' "$1";; *) printf '%s' "$PWD/$1";; esac; }

[ $# -eq 4 ] || [ $# -eq 5 ] || refuse "the call is kosu.sh REPO DIR LOG WORKERS [DIR2]"
for a in "$@"; do [ -n "$a" ] || refuse "an argument is empty"; done
REPO=$(abs "$1"); DIR=$(abs "$2"); LOG=$(abs "$3"); WORKERS=$4; NEW=
[ $# -eq 4 ] || NEW=$(abs "$5")
[[ $WORKERS =~ ^[1-9][0-9]*$ ]] || refuse "WORKERS is not a positive number"
[ -f "$REPO/v09/run_study.py" ] && [ -d "$REPO/v07" ] && [ -d "$REPO/v08" ] || refuse "REPO holds no v09/run_study.py, v07 and v08"
[ -z "$(find "$REPO/v09" "$REPO/v08" "$REPO/v07" \( -name __pycache__ -o -name '*.pyc' \) -print)" ] || refuse "byte code in the code folders"
[ -f "$DIR/PLAN.json" ] || refuse "DIR is not a prepared folder"

PY="C:/Users/user/AppData/Local/Python/pythoncore-3.14-64/python.exe"
unset PYTHONPATH PYTHONIOENCODING GIT_OPTIONAL_LOCKS
export PYTHONDONTWRITEBYTECODE=1 TESARON_FROZEN="$REPO"

# ---- what an earlier call may have left running; printed: the number of workers of DIR and DIR2, of learning processes without their worker
LOOK='
import ctypes, os, sys
from ctypes import wintypes as w
kernel, nt, shell = ctypes.WinDLL("kernel32"), ctypes.WinDLL("ntdll"), ctypes.WinDLL("shell32")
kernel.CreateToolhelp32Snapshot.restype = kernel.OpenProcess.restype = w.HANDLE
kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
kernel.CloseHandle.argtypes = [w.HANDLE]
kernel.GetProcessTimes.argtypes = [w.HANDLE] + [ctypes.POINTER(w.FILETIME)] * 4
nt.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.c_void_p]
kernel.LocalFree.argtypes = [ctypes.c_void_p]
shell.CommandLineToArgvW.argtypes = [w.LPCWSTR, ctypes.POINTER(ctypes.c_int)]
shell.CommandLineToArgvW.restype = ctypes.POINTER(w.LPWSTR)


class Entry(ctypes.Structure):  # PROCESSENTRY32W
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t), ("module", w.DWORD),
                ("threads", w.DWORD), ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD), ("exe", w.WCHAR * 260)]


class Text(ctypes.Structure):  # UNICODE_STRING
    _fields_ = [("length", w.USHORT), ("room", w.USHORT), ("buffer", ctypes.c_void_p)]


kernel.Process32FirstW.argtypes = kernel.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(Entry)]


def look(pid):  # (time of creation, command line), None for a process that cannot be opened
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return None
    times, room = [w.FILETIME() for _ in range(4)], ctypes.create_string_buffer(70000)
    known = kernel.GetProcessTimes(handle, *times)
    status = nt.NtQueryInformationProcess(handle, 60, room, len(room), None)  # 60: the command line
    kernel.CloseHandle(handle)
    if not known or status:
        return None
    text = Text.from_buffer(room)
    return ((times[0].dwHighDateTime << 32) | times[0].dwLowDateTime, ctypes.wstring_at(text.buffer, text.length // 2))


def words(line):  # the arguments, as Windows splits them: a path may hold spaces
    count = ctypes.c_int()
    split = shell.CommandLineToArgvW(line, ctypes.byref(count))
    out = [split[i] for i in range(count.value)]
    kernel.LocalFree(split)
    return out


def same(path):
    return os.path.normcase(os.path.abspath(path))


if look(os.getpid()) is None:
    sys.exit(1)  # the way of looking does not work here
snapshot, entry, found = kernel.CreateToolhelp32Snapshot(2, 0), Entry(), {}
entry.size = ctypes.sizeof(Entry)
more = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
while more:
    found[entry.pid] = (entry.parent, entry.exe.lower())
    more = kernel.Process32NextW(snapshot, ctypes.byref(entry))
folders = {same(a) for a in sys.argv[1:]}
workers = orphans = 0
for pid, (parent, exe) in found.items():
    mine = look(pid) if exe.startswith("python") and pid != os.getpid() else None
    if mine is None:
        continue
    command = words(mine[1])
    if command[-2:] == ["-m", "course.learn_process"]:
        above = look(parent) if parent in found else None
        orphans += above is None or above[0] > mine[0]  # a younger process has only taken the number of the parent
    elif any(os.path.basename(a) == "run_study.py" for a in command):
        workers += any(a in ("--out", "--new") and same(b) in folders for a, b in zip(command, command[1:]))
sys.stdout.write(f"{workers} {orphans}")
'
left=$("$PY" -I -B - "$DIR" ${NEW:+"$NEW"} <<< "$LOOK") || refuse "the processes cannot be looked at"
[ "$left" = "0 0" ] || refuse "still running from an earlier call: ${left% *} workers, ${left#* } learning processes without a worker; wait until they end or end them"
if [ -z "$NEW" ]; then OUT=$DIR; LOGS=$LOG/run; WHAT=run; else OUT=$NEW; LOGS=$LOG/repeat; WHAT=repetition; fi
mkdir -p "$LOGS" || refuse "LOG cannot be made"
cd "$REPO/v09" || refuse "REPO/v09 cannot be entered"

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
        b=$((a + STEP)); [ $b -le $TOTAL ] || b=$TOTAL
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
