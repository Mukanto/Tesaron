#!/bin/bash
# The run of v0.9 and, only if it ends with 0, its repetition. The same call resumes both.
A="E:/Claude Projects/Tesaron_arsiv/2026-12-30_v09_kosu"; R="E:/Claude Projects/Tesaron"
if [ ! -f "$A/kosu1/LISTING.json" ]; then bash "$A/kosu.sh" "$R" "$A/kosu1" "$A/log" 7 >> "$A/log/kosu1.txt" 2>&1; e=$?; echo "run exit $e $(date '+%F %T')"; [ $e -eq 0 ] || exit $e; fi
bash "$A/kosu.sh" "$R" "$A/kosu1" "$A/log" 7 "$A/kosu2" >> "$A/log/kosu2.txt" 2>&1; e=$?; echo "repetition exit $e $(date '+%F %T')"; tail -2 "$A/log/kosu2.txt"; exit $e
